import json

import pytest

from blender_assets_mcp import common, server


def _seed(source: str, asset_id: str, resolution: str, metadata: dict, filename: str = "asset.blend", size: int = 128):
    def populate(data):
        if filename:
            (data / filename).write_bytes(b"x" * size)
            return filename
        (data / "albedo.jpg").write_bytes(b"x" * size)
        return ""

    return common.cached_asset(
        source,
        asset_id,
        resolution,
        metadata,
        populate,
        allow_directory=not filename,
    )


def test_list_cached_assets_empty(isolated_cache):
    result = server.list_cached_assets()
    assert result["count"] == 0
    assert result["total_bytes"] == 0
    assert result["assets"] == []


def test_list_cached_assets_filters(isolated_cache):
    _seed("polyhaven", "wooden_crate_01", "1k", {"kind": "model", "license": common.CC0, "name": "Wooden Crate"}, size=200)
    _seed("ambientcg", "Marble021", "2k", {"kind": "material", "license": common.CC0}, filename="", size=300)
    _seed("blenderkit", "abc-123", "1k", {"kind": "hdri", "license": "cc_zero", "name": "Studio Sky"}, filename="sky.exr", size=500)

    all_assets = server.list_cached_assets()
    assert all_assets["count"] == 3
    assert all_assets["total_bytes"] == 1000
    assert [a["source"] for a in all_assets["assets"]] == ["ambientcg", "blenderkit", "polyhaven"]

    only_models = server.list_cached_assets(kind="model")
    assert [a["id"] for a in only_models["assets"]] == ["wooden_crate_01"]

    only_ambient = server.list_cached_assets(sources=["ambientcg"])
    assert [a["id"] for a in only_ambient["assets"]] == ["Marble021"]
    assert only_ambient["assets"][0]["path"].endswith("/data")

    by_query = server.list_cached_assets(query="crate 1k")
    assert [a["id"] for a in by_query["assets"]] == ["wooden_crate_01"]


def test_list_cached_assets_skips_tampered_entries(isolated_cache):
    _seed("polyhaven", "valid_asset", "1k", {"kind": "model", "license": common.CC0, "name": "Valid"})

    # Wrong hash path for claimed identity
    bogus = isolated_cache / "polyhaven" / "v2" / "a" / "b" / "c"
    (bogus / "data").mkdir(parents=True)
    (bogus / "data" / "x.blend").write_bytes(b"x")
    (bogus / "manifest.json").write_text(json.dumps({
        "identity": {"source": "polyhaven", "id": "forged", "resolution": "1k", "kind": "model"},
        "main": "x.blend",
        "files": {"x.blend": 1},
    }))

    # Path traversal in main
    real = common.asset_dir("polyhaven", "escape", "1k")
    (real / "data").mkdir(parents=True)
    (real / "manifest.json").write_text(json.dumps({
        "identity": {"source": "polyhaven", "id": "escape", "resolution": "1k", "kind": "model"},
        "main": "../manifest.json",
        "files": {"../manifest.json": 1},
    }))

    result = server.list_cached_assets()
    assert [a["id"] for a in result["assets"]] == ["valid_asset"]


def test_list_cached_assets_validates_args(isolated_cache):
    with pytest.raises(ValueError, match="kind must be one of"):
        server.list_cached_assets(kind="shader")
    with pytest.raises(ValueError, match="sources must be among"):
        server.list_cached_assets(sources=["sketchfab"])
