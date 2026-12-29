import json
import os

from blender_assets_mcp import polyhaven


def test_running_server_refreshes_expired_catalog(isolated_cache, monkeypatch):
    isolated_cache.mkdir(exist_ok=True)
    path = isolated_cache / "polyhaven-models.json"
    path.write_text(json.dumps({"old": {}}))
    os.utime(path, (100, 100))
    monkeypatch.setattr(polyhaven.time, "time", lambda: 100 + polyhaven.CATALOG_TTL - 1)
    monkeypatch.setattr(polyhaven, "get_json", lambda *_: {"new": {}})
    assert polyhaven.catalog("model") == {"old": {}}
    monkeypatch.setattr(polyhaven.time, "time", lambda: 100 + polyhaven.CATALOG_TTL)
    assert polyhaven.catalog("model") == {"new": {}}
