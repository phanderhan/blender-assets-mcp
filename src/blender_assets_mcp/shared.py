"""One MCP process, with an independent stdio protocol session per Unix connection."""
import asyncio
import os
import select
import socket
import sys

SOCKET = "/tmp/blender-assets.sock"


class Output:
    def __init__(self, writer):
        self.writer = writer

    async def write(self, text):
        self.writer.write(text.encode())

    async def flush(self):
        await self.writer.drain()


async def serve():
    from mcp.server.stdio import stdio_server

    from .server import mcp

    # Same low-level session setup as FastMCP.run_stdio_async, with per-client streams.
    server = mcp._mcp_server

    async def session(reader, writer):
        try:
            async with stdio_server(stdin=reader, stdout=Output(writer)) as streams:
                await server.run(*streams, server.create_initialization_options())
        finally:
            writer.close()

    async with await asyncio.start_unix_server(session, SOCKET, limit=4 * 1024 * 1024) as listener:
        os.chmod(SOCKET, 0o600)
        await listener.serve_forever()


def connect():
    # Relay bytes only. The client owns this docker exec, never the listener.
    with socket.socket(socket.AF_UNIX) as peer:
        peer.connect(SOCKET)
        while True:
            ready, _, _ = select.select([peer, sys.stdin], [], [])
            for stream in ready:
                data = os.read(stream.fileno(), 65536)
                if not data:
                    return
                if stream is peer:
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
                else:
                    peer.sendall(data)


if __name__ == "__main__":
    if sys.argv[1:] == ["connect"]:
        connect()
    elif sys.argv[1:] == ["serve"]:
        asyncio.run(serve())
    else:
        sys.exit("Expected serve or connect")
