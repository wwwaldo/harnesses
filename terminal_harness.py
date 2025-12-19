"""
Terminal Harness for AI Agents

A sandboxed terminal environment for safely executing commands from AI agents.
"""

import subprocess
import os
import time
import signal
import resource
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum


class ExecutionResult(Enum):
    SUCCESS = "success"
    TIMEOUT = "timeout"
    MEMORY_LIMIT = "memory_limit"
    ERROR = "error"
    SECURITY_VIOLATION = "security_violation"


@dataclass
class CommandOutput:
    """Result of a command execution"""
    stdout: str
    stderr: str
    exit_code: int
    execution_time: float
    result_type: ExecutionResult
    memory_used: Optional[int] = None  # in bytes


class TerminalHarness:
    """
    A terminal harness that provides a sandboxed environment for AI agents
    to execute commands safely.
    """
    
    # Dangerous commands that should be blocked
    BLOCKED_COMMANDS = [
        'rm -rf /',
        'format',
        'mkfs',
        'dd if=/dev/zero',
        'shutdown',
        'reboot',
        'halt',
        'poweroff',
    ]
    
    # Commands that require special handling
    RESTRICTED_COMMANDS = [
        'sudo',
        'su',
        'chmod 777',
        'chown',
    ]
    
    def __init__(
        self,
        work_dir: Optional[str] = None,
        timeout: int = 30,
        max_memory_mb: int = 512,
        allow_network: bool = True,
        strict_mode: bool = True
    ):
        """
        Initialize the terminal harness.
        
        Args:
            work_dir: Working directory for commands (creates temp dir if None)
            timeout: Maximum execution time in seconds
            max_memory_mb: Maximum memory usage in MB
            allow_network: Whether to allow network access
            strict_mode: Enable strict security checks
        """
        self.work_dir = work_dir or tempfile.mkdtemp(prefix='harness_')
        self.timeout = timeout
        self.max_memory_mb = max_memory_mb
        self.allow_network = allow_network
        self.strict_mode = strict_mode
        
        # Ensure work directory exists
        Path(self.work_dir).mkdir(parents=True, exist_ok=True)
        
        # Track running processes
        self.active_processes: Dict[int, subprocess.Popen] = {}
    
    def _check_security(self, command: str) -> Tuple[bool, Optional[str]]:
        """
        Check if a command is safe to execute.
        
        Returns:
            (is_safe, error_message)
        """
        command_lower = command.lower()
        
        # Check for blocked commands
        for blocked in self.BLOCKED_COMMANDS:
            if blocked in command_lower:
                return False, f"Blocked command detected: {blocked}"
        
        # Check for restricted commands in strict mode
        if self.strict_mode:
            for restricted in self.RESTRICTED_COMMANDS:
                if restricted in command_lower:
                    return False, f"Restricted command in strict mode: {restricted}"
        
        return True, None
    
    def _set_resource_limits(self):
        """Set resource limits for the process."""
        # Set memory limit (RSS - Resident Set Size)
        max_memory_bytes = self.max_memory_mb * 1024 * 1024
        resource.setrlimit(
            resource.RLIMIT_AS,
            (max_memory_bytes, max_memory_bytes)
        )
        
        # Set CPU time limit
        resource.setrlimit(
            resource.RLIMIT_CPU,
            (self.timeout, self.timeout)
        )
    
    def execute(
        self,
        command: str,
        shell: bool = True,
        env: Optional[Dict[str, str]] = None
    ) -> CommandOutput:
        """
        Execute a command in the harnessed environment.
        
        Args:
            command: Command to execute
            shell: Whether to use shell execution
            env: Environment variables (merged with current env)
        
        Returns:
            CommandOutput with execution results
        """
        start_time = time.time()
        
        # Security check
        is_safe, error_msg = self._check_security(command)
        if not is_safe:
            return CommandOutput(
                stdout="",
                stderr=error_msg or "Security violation",
                exit_code=1,
                execution_time=0.0,
                result_type=ExecutionResult.SECURITY_VIOLATION
            )
        
        # Prepare environment
        exec_env = os.environ.copy()
        if env:
            exec_env.update(env)
        
        # Prepare command execution
        try:
            # Use preexec_fn to set resource limits in child process
            process = subprocess.Popen(
                command,
                shell=shell,
                cwd=self.work_dir,
                env=exec_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                preexec_fn=self._set_resource_limits if shell else None,
                start_new_session=True  # Create new process group
            )
            
            self.active_processes[process.pid] = process
            
            # Execute with timeout
            try:
                stdout, stderr = process.communicate(timeout=self.timeout)
                exit_code = process.returncode
                result_type = ExecutionResult.SUCCESS if exit_code == 0 else ExecutionResult.ERROR
                
            except subprocess.TimeoutExpired:
                # Kill the process and its children
                process.kill()
                process.wait()
                stdout, stderr = "", f"Command timed out after {self.timeout} seconds"
                exit_code = 1
                result_type = ExecutionResult.TIMEOUT
            
            finally:
                if process.pid in self.active_processes:
                    del self.active_processes[process.pid]
            
            execution_time = time.time() - start_time
            
            return CommandOutput(
                stdout=stdout,
                stderr=stderr,
                exit_code=exit_code,
                execution_time=execution_time,
                result_type=result_type
            )
            
        except MemoryError:
            return CommandOutput(
                stdout="",
                stderr="Memory limit exceeded",
                exit_code=1,
                execution_time=time.time() - start_time,
                result_type=ExecutionResult.MEMORY_LIMIT
            )
        except Exception as e:
            return CommandOutput(
                stdout="",
                stderr=f"Execution error: {str(e)}",
                exit_code=1,
                execution_time=time.time() - start_time,
                result_type=ExecutionResult.ERROR
            )
    
    def cleanup(self):
        """Clean up the harness environment."""
        # Kill any remaining processes
        for pid, process in list(self.active_processes.items()):
            try:
                process.kill()
                process.wait()
            except:
                pass
        
        self.active_processes.clear()
        
        # Optionally remove work directory
        # Uncomment if you want to clean up temp directories
        # if os.path.exists(self.work_dir) and self.work_dir.startswith(tempfile.gettempdir()):
        #     shutil.rmtree(self.work_dir)
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()


# Example usage
if __name__ == "__main__":
    # Create a harness instance
    with TerminalHarness(timeout=10, max_memory_mb=256) as harness:
        # Execute a simple command
        result = harness.execute("echo 'Hello, World!'")
        print(f"Exit code: {result.exit_code}")
        print(f"Stdout: {result.stdout}")
        print(f"Stderr: {result.stderr}")
        print(f"Execution time: {result.execution_time:.2f}s")
        
        # Try a blocked command
        result = harness.execute("rm -rf /")
        print(f"\nBlocked command result: {result.result_type}")
        print(f"Error: {result.stderr}")

