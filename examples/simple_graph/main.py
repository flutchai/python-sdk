"""
Simple graph service

Minimal example showing how to create a graph service with Flutch Python SDK.
"""

import asyncio

from flutch_sdk import UniversalGraphModule, VersionConfig, VersioningConfig, bootstrap

from builder import SimpleGraphBuilder


def main():
    """Create and run the graph service"""

    # Create FastAPI app with graph builder
    app = UniversalGraphModule.for_root(
        versioning=[
            VersioningConfig(
                base_graph_type="example.simple",
                versions=[
                    VersionConfig(
                        version="1.0.0",
                        builder_class=SimpleGraphBuilder,
                        is_default=True,
                    )
                ],
            )
        ],
        title="Simple Graph Service",
        description="Example graph service powered by Flutch Python SDK",
        version="1.0.0",
    )

    # Bootstrap and run
    print("Starting Simple Graph Service...")
    print("Available at: http://localhost:3000")
    print("API docs: http://localhost:3000/docs")
    print("")

    asyncio.run(bootstrap(app, port=3000))


if __name__ == "__main__":
    main()
