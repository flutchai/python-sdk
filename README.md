# @flutchai/python-sdk

Production-ready Python SDK for building LangGraph-based microservices.

## Status

✅ **MVP Ready** - Version 0.1.0

Core functionality implemented with full compatibility with the Node SDK. Ready for testing and development use.

## Overview

`flutch-sdk` is a self-contained foundation package that **turns your graph logic into a production-ready microservice**. Write your graph builder, and the SDK handles everything else: REST API, streaming, health checks, metrics, callbacks, and versioning.

## What's Included

### Core Components

- **UniversalGraphModule** - FastAPI application bootstrap for graph services
- **AbstractGraphBuilder** - Base class for implementing graph builders
- **GraphController** - REST API controller with standard endpoints
- **CallbackController** - Callback system for interactive flows

### Interfaces & Types

- **IGraphService** - Standard interface for all graph services
- **GraphRequestPayload** / **GraphResponsePayload** - Request/response contracts
- **RunnableConfig** - Graph execution configuration
- **CallbackRecord** / **CallbackResult** - Callback system types

### Engine Components

- **LangGraphEngine** - LangGraph Python integration
- **EventProcessor** - Stream event processing with metrics collection
- **ApiCallTracer** - API call tracing and sanitization utilities

### Utilities

- **GraphTypeUtils** - Version parsing and normalization
- **ContextLogger** - OpenTelemetry-based structured logging
- **Error utilities** - Standardized error handling

## Installation

```bash
pip install flutch-sdk
```

## Quick Start

```python
import asyncio
from flutch_sdk import (
    AbstractGraphBuilder,
    UniversalGraphModule,
    VersionConfig,
    VersioningConfig,
    bootstrap
)
from langgraph.graph import StateGraph, START, END

class MyGraphBuilder(AbstractGraphBuilder["1.0.0"]):
    version = "1.0.0"

    async def build_graph(self, payload=None):
        workflow = StateGraph(MyState)
        workflow.add_node("process", self.process_node)
        workflow.add_edge(START, "process")
        workflow.add_edge("process", END)
        return workflow.compile()

    async def process_node(self, state):
        return {"result": "processed"}

# Create FastAPI app with graph builder
app = UniversalGraphModule.for_root(
    versioning=[
        VersioningConfig(
            base_graph_type="mycompany.mygraph",
            versions=[
                VersionConfig(version="1.0.0", builder_class=MyGraphBuilder)
            ]
        )
    ],
    title="My Graph Service"
)

# Run the service
asyncio.run(bootstrap(app, port=3000))
```

Your graph service is now running at `http://localhost:3000` with:
- ✅ REST API at `/generate` and `/stream`
- ✅ Health check at `/health`
- ✅ API documentation at `/docs`
- ✅ Graph registry at `/registry`

## Documentation

- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md) - Detailed development roadmap
- [Architecture](docs/ARCHITECTURE.md) - Complete system architecture
- [API Reference](docs/API_REFERENCE.md) - API documentation
- [Verification Checklist](docs/VERIFICATION_CHECKLIST.md) - Quality assurance

## Compatibility

- **Python:** 3.10+
- **LangChain Core:** 1.0.0+
- **LangGraph:** 1.0.0+
- **FastAPI:** 0.104.0+

## Node SDK Compatibility

This Python SDK is designed to be fully compatible with [@flutchai/flutch-sdk](https://github.com/flutchai/node-sdk):

- ✅ Identical API contracts (GraphRequestPayload, GraphResponsePayload)
- ✅ Same message format (LangChain Messages)
- ✅ Compatible checkpoint format (MongoDB)
- ✅ Same graph type versioning (company.name::version)
- ✅ Interoperable with Node SDK services

## Development

```bash
# Clone repository
git clone https://github.com/flutchai/python-sdk
cd python-sdk

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/ tests/
ruff check src/ tests/

# Type check
mypy src/
```

## License

MIT

## Links

- [Node SDK](https://github.com/flutchai/node-sdk)
- [Main Project](https://github.com/flutchai/flutch3)
- [Documentation](https://docs.flutch.ai)
