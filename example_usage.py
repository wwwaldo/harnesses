"""
Example usage of the terminal harness for AI agents.
"""

from terminal_harness import TerminalHarness, CommandOutput
from docker_harness import DockerTerminalHarness


def example_basic_harness():
    """Example using the basic process-based harness."""
    print("=== Basic Terminal Harness Example ===\n")
    
    with TerminalHarness(
        timeout=10,
        max_memory_mb=256,
        strict_mode=True
    ) as harness:
        # Safe command
        result = harness.execute("ls -la")
        print(f"Command: ls -la")
        print(f"Exit code: {result.exit_code}")
        print(f"Output:\n{result.stdout}")
        print(f"Execution time: {result.execution_time:.2f}s\n")
        
        # Command with output
        result = harness.execute("python3 -c 'print(\"Hello from Python!\")'")
        print(f"Command: python3 -c 'print(\"Hello from Python!\")'")
        print(f"Output: {result.stdout.strip()}\n")
        
        # Blocked command
        result = harness.execute("rm -rf /")
        print(f"Command: rm -rf /")
        print(f"Result: {result.result_type}")
        print(f"Error: {result.stderr}\n")


def example_docker_harness():
    """Example using the Docker-based harness."""
    print("=== Docker Terminal Harness Example ===\n")
    
    try:
        with DockerTerminalHarness(
            image="python:3.11-slim",
            timeout=30,
            max_memory_mb=512
        ) as harness:
            # Execute Python code
            result = harness.execute("python --version && echo 'Container is working!'")
            print(f"Command: python --version && echo 'Container is working!'")
            print(f"Exit code: {result.exit_code}")
            print(f"Output:\n{result.stdout}")
            
    except Exception as e:
        print(f"Docker harness requires Docker to be running: {e}")


def example_agent_simulation():
    """Simulate an AI agent using the harness."""
    print("=== AI Agent Simulation ===\n")
    
    with TerminalHarness(timeout=15) as harness:
        # Simulate an AI agent's command sequence
        commands = [
            "pwd",
            "echo 'Creating a file...' > test.txt",
            "cat test.txt",
            "ls -la test.txt",
            "rm test.txt",
            "echo 'Cleanup complete'"
        ]
        
        for i, cmd in enumerate(commands, 1):
            print(f"Step {i}: {cmd}")
            result = harness.execute(cmd)
            if result.stdout:
                print(f"  Output: {result.stdout.strip()}")
            if result.stderr and result.exit_code != 0:
                print(f"  Error: {result.stderr.strip()}")
            print(f"  Status: {'✓' if result.exit_code == 0 else '✗'}\n")


if __name__ == "__main__":
    example_basic_harness()
    print("\n" + "="*50 + "\n")
    example_agent_simulation()
    print("\n" + "="*50 + "\n")
    example_docker_harness()

