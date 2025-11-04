# Simple Graph Example

Minimal example of a graph service using Flutch Python SDK.

## What This Is

A basic conversational AI graph that echoes user messages with a friendly greeting.

## Quick Start

### 1. Install Dependencies

```bash
# From python-sdk root
pip install -e ".[dev]"
```

### 2. Run the Service

```bash
cd examples/simple_graph
python main.py
```

The service will start on `http://localhost:3000`

### 3. Test the API

**Health Check:**
```bash
curl http://localhost:3000/health
```

**Generate Answer:**
```bash
curl -X POST http://localhost:3000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "requestId": "req_001",
    "threadId": "thread_001",
    "userId": "user_001",
    "agentId": "agent_001",
    "message": {
      "type": "human",
      "content": "Hello!"
    },
    "graphType": "example.simple::1.0.0",
    "graphSettings": {}
  }'
```

**Stream Answer:**
```bash
curl -X POST http://localhost:3000/stream \
  -H "Content-Type: application/json" \
  -d '{
    "requestId": "req_002",
    "threadId": "thread_001",
    "userId": "user_001",
    "agentId": "agent_001",
    "message": {
      "type": "human",
      "content": "Tell me a story"
    },
    "graphType": "example.simple::1.0.0",
    "graphSettings": {}
  }'
```

## Project Structure

```
simple_graph/
├── README.md           # This file
├── main.py            # Application entry point
├── builder.py         # Graph builder implementation
└── graph.manifest.json # Graph metadata
```

## How It Works

1. **builder.py** - Implements `SimpleGraphBuilder` that creates a basic StateGraph
2. **main.py** - Bootstraps the FastAPI app using `UniversalGraphModule`
3. **graph.manifest.json** - Provides metadata about the graph

## Next Steps

- Add LLM integration (OpenAI, Anthropic, etc.)
- Implement tool calling
- Add state persistence with checkpoints
- Create multiple versions
