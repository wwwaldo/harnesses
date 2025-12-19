# Terminal Harness for AI Agents

A terminal harness is a sandboxed environment that allows AI agents to execute terminal commands safely with controlled resources and security restrictions.

## Key Features

1. **Sandboxed Execution**: Commands run in isolated environments
2. **Resource Limits**: CPU, memory, and time constraints
3. **Security**: Restricted access to dangerous operations
4. **Output Capture**: Captures stdout, stderr, and exit codes
5. **Session Management**: Clean state for each agent session

## Architecture Options

### 1. Process-based (Simple)
- Uses subprocess with resource limits
- Good for basic use cases
- Limited isolation

### 2. Container-based (Recommended)
- Uses Docker containers
- Strong isolation
- Easy cleanup
- Resource limits via Docker

### 3. VM-based (Maximum Security)
- Full virtual machine isolation
- Highest security
- More overhead

## Implementation

This repository includes a Python-based implementation that can work with:
- Direct subprocess execution (simple)
- Docker containers (recommended for production)

