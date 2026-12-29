#!/usr/bin/env python3
"""List downloaded Blender assets stored in the local MCP cache volume."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from blender_assets_mcp.common import KINDS, list_cached_assets  # noqa: E402

DEFAULT_VOLUME_CACHE = Path("/Volumes/BlenderAssetsMCP/cache")
SOURCES = ("polyhaven", "ambientcg", "blenderkit")


def format_size(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MiB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KiB"
    return f"{num_bytes} B"


def main() -> int:
    parser = argparse.ArgumentParser(description="List cached assets in the Blender Assets MCP volume.")
    parser.add_argument("query", nargs="*", help="Optional filter words (matches name, id, source, kind, resolution)")
    parser.add_argument("-s", "--source", action="append", choices=SOURCES, help="Filter by source (repeatable)")
    parser.add_argument("-k", "--kind", default="any", choices=(*KINDS, "any"), help="Filter by asset kind")
    parser.add_argument("--cache-dir", help="Override cache directory")
    parser.add_argument("--paths", action="store_true", help="Show full local file/directory paths")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON")
    args = parser.parse_args()

    cache = args.cache_dir or os.environ.get("BLENDER_ASSETS_CACHE") or os.environ.get("ASSET_CACHE_DIR")
    if not cache and DEFAULT_VOLUME_CACHE.is_dir():
        cache = str(DEFAULT_VOLUME_CACHE)
    if cache:
        os.environ["BLENDER_ASSETS_CACHE"] = cache

    result = list_cached_assets(sources=args.source, kind=args.kind, query=" ".join(args.query))
    if args.as_json:
        print(json.dumps(result, indent=2))
        return 0

    assets = result["assets"]
    if not assets:
        print(f"No cached assets found in {result['cache_dir']}")
        return 0

    name_width = max(len("NAME (ID)"), *(len(a["name"] if a["name"] == a["id"] else f"{a['name']} ({a['id']})") for a in assets))
    name_width = min(name_width, 52)
    header = f"{'SOURCE':10}  {'KIND':8}  {'RES':4}  {'SIZE':>9}  {'NAME (ID)':<{name_width}}"
    if args.paths:
        header += "  PATH"
    print(header)
    print("-" * len(header))
    for a in assets:
        label = a["name"] if a["name"] == a["id"] else f"{a['name']} ({a['id']})"
        line = f"{a['source']:10}  {a['kind']:8}  {a['resolution']:4}  {format_size(a['size_bytes']):>9}  {label:<{name_width}}"
        if args.paths:
            line += f"  {a['path']}"
        print(line)
    print(f"\n{result['count']} asset(s), {format_size(result['total_bytes'])} total in {result['cache_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
