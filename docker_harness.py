"""
Docker-based Terminal Harness for AI Agents

A more secure terminal harness using Docker containers for better isolation.
"""

import docker
import tempfile
import os
from pathlib import Path
from typing import Dict, Optional
from terminal_harness import CommandOutput, ExecutionResult
import time


class DockerTerminalHarness:
    """
    A terminal harness using Docker containers for maximum isolation.
    """
    
    def __init__(
        self,
        image: str = "python:3.11-slim",
        timeout: int = 30,
        max_memory_mb: int = 512,
        cpu_limit: float = 1.0,
        work_dir: str = "/workspace"
    ):
        """
        Initialize the Docker-based harness.
        
        Args:
            image: Docker image to use
            timeout: Maximum execution time in seconds
            max_memory_mb: Maximum memory in MB
            cpu_limit: CPU limit (1.0 = 1 full CPU)
            work_dir: Working directory inside container
        """
        self.client = docker.from_env()
        self.image = image
        self.timeout = timeout
        self.max_memory_mb = max_memory_mb
        self.cpu_limit = cpu_limit
        self.work_dir = work_dir
        self.container = None
        
        # Ensure image exists
        try:
            self.client.images.get(image)
        except docker.errors.ImageNotFound:
            print(f"Pulling image {image}...")
            self.client.images.pull(image)
    
    def execute(self, command: str, env: Optional[Dict[str, str]] = None) -> CommandOutput:
        """
        Execute a command in a Docker container.
        
        Args:
            command: Command to execute
            env: Environment variables
        
        Returns:
            CommandOutput with execution results
        """
        start_time = time.time()
        
        try:
            # Create container with resource limits
            self.container = self.client.containers.run(
                self.image,
                command=f"sh -c '{command}'",
                detach=True,
                mem_limit=f"{self.max_memory_mb}m",
                cpu_period=100000,
                cpu_quota=int(self.cpu_limit * 100000),
                working_dir=self.work_dir,
                environment=env or {},
                network_disabled=False,  # Set to True to disable network
                remove=True,  # Auto-remove after execution
                stdout=True,
                stderr=True,
                text=True
            )
            
            # Wait for completion with timeout
            try:
                exit_code = self.container.wait(timeout=self.timeout)
                stdout = self.container.logs(stdout=True, stderr=False)
                stderr = self.container.logs(stdout=False, stderr=True)
                
                result_type = ExecutionResult.SUCCESS if exit_code == 0 else ExecutionResult.ERROR
                
            except Exception as e:
                # Container timed out or error
                self.container.kill()
                exit_code = 1
                stdout = ""
                stderr = f"Container execution error: {str(e)}"
                result_type = ExecutionResult.TIMEOUT
            
            execution_time = time.time() - start_time
            
            return CommandOutput(
                stdout=stdout.decode() if isinstance(stdout, bytes) else stdout,
                stderr=stderr.decode() if isinstance(stderr, bytes) else stderr,
                exit_code=exit_code,
                execution_time=execution_time,
                result_type=result_type
            )
            
        except docker.errors.ContainerError as e:
            return CommandOutput(
                stdout="",
                stderr=f"Docker container error: {str(e)}",
                exit_code=1,
                execution_time=time.time() - start_time,
                result_type=ExecutionResult.ERROR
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
        """Clean up containers."""
        if self.container:
            try:
                self.container.remove(force=True)
            except:
                pass
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()


# Example usage
if __name__ == "__main__":
    with DockerTerminalHarness() as harness:
        result = harness.execute("echo 'Hello from Docker!' && python --version")
        print(f"Exit code: {result.exit_code}")
        print(f"Stdout: {result.stdout}")
        print(f"Stderr: {result.stderr}")

