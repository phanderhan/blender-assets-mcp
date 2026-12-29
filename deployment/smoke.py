"""Run from the checkout on macOS with ASSET_CACHE_DIR set and Docker ready."""

import json
import select
import subprocess
import sys


def request(p, method, params, identifier=None):
    msg = {"jsonrpc": "2.0", "method": method, "params": params}
    if identifier is not None:
        msg["id"] = identifier
    print(json.dumps(msg), file=p.stdin, flush=True)
    if identifier is None:
        return
    assert select.select([p.stdout], [], [], 35)[0], method
    response = json.loads(p.stdout.readline())
    assert response["id"] == identifier and "result" in response, response
    return response["result"]


def close(p):
    p.stdin.close()
    assert p.wait(timeout=10) == 0


def check():
    clients = []
    try:
        for _ in range(2):
            clients.append(
                subprocess.Popen(
                    ["deployment/launch.sh"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                )
            )
        for p in clients:
            request(
                p,
                "initialize",
                {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "smoke", "version": "1"},
                },
                1,
            )
            request(p, "notifications/initialized", {})
            tools = request(p, "tools/list", {}, 2)["tools"]
            assert {t["name"] for t in tools} == {
                "search_free_assets",
                "download_free_asset",
                "list_cached_assets",
            }
        close(clients[0])
        assert request(clients[1], "ping", {}, 3) == {}
        if "--online" in sys.argv:
            args = {
                "query": "chair",
                "kind": "model",
                "sources": ["polyhaven"],
                "limit": 1,
            }
            result = request(
                clients[1],
                "tools/call",
                {"name": "search_free_assets", "arguments": args},
                4,
            )
            assert not result.get("isError"), result
            payload = result.get("structuredContent") or json.loads(
                result["content"][0]["text"]
            )
            assert payload["results"], payload
            print(payload["results"][0]["name"])
        close(clients[1])
        print("Both sessions passed")
    finally:
        for p in clients:
            if p.poll() is None:
                p.stdin.close()
                p.wait(timeout=10)


if __name__ == "__main__":
    check()
