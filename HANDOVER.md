# Handover — `blender-assets-mcp` (Hardened Shared Deployment)

Snapshot: 2026-12-29. Check `git status`, active containers, and mounted volumes before acting.

## Repository & Branch Strategy

- **Local checkout:** `/Users/pjoseph/projects/blender-assets-mcp`
- **Active branch:** `security/hardening` (pushed to `origin`, fork `phanderhan/blender-assets-mcp`)
- **Clean upstream mirror:** `main` tracks `upstream/main` (`TimotheFCN/blender-assets-mcp`, `5282f47`). Keep `main` untouched so future upstream updates can be pulled cleanly and merged/rebased into `security/hardening`.

## Architecture

Two Docker Compose containers under project `blender-assets-trial` ([compose.yaml](compose.yaml)):

1. **`firewall` (`blender-assets-firewall:local`):**
   - Runs `deployment/firewall.sh` with `NET_ADMIN` only, read-only root, no asset mount, no published ports.
   - Default-deny IPv4 and IPv6; allows Docker embedded DNS (`127.0.0.11:53`) and public IPv4 TCP/443 while dropping private, loopback, link-local, CGNAT, and special ranges.
2. **`server` (`blender-assets-server:local`):**
   - Shares `firewall`'s network namespace (`network_mode: service:firewall`), UID/GID `65532`, `cap_drop: [ALL]`, `no-new-privileges`, read-only root, 768 MiB `/tmp` tmpfs.
   - Runs `python -m blender_assets_mcp.shared serve` listening on `/tmp/blender-assets.sock` (`0600`).
   - Serializes tool calls on a single worker thread (`ThreadPoolExecutor(max_workers=1)`) to protect cache mutations.
   - MCP clients (Codex, Antigravity, etc.) invoke `deployment/launch.sh`, which checks the cache mount, serializes `docker compose up` via macOS `shlock`, and relays stdio over `docker exec -i ... blender_assets_mcp.shared connect`.

## Storage & Cache Volume

- **Volume:** Native 10 GB quota-limited APFS volume `BlenderAssetsMCP` on internal container `disk3` (`disk3s7`), which macOS **auto-mounts at `/Volumes/BlenderAssetsMCP` on boot**.
- **Cache directory:** `/Volumes/BlenderAssetsMCP/cache` (mode `0700`, bind-mounted at the same path inside `server` with `create_host_path: false`).
- **Cache layout:** Hardened content-addressed layout `<source>/v2/<sha256(source)>/<sha256(id)>/<sha256(resolution)>/` with `manifest.json` + `data/`.
- **Legacy backup:** The previous disk image (`~/Library/Application Support/BlenderAssetsMCP/Assets.sparseimage`) was left untouched as a backup after verifying zero differences (`diff -rq`) during migration and can be removed whenever no longer needed.
- **Related reboot notes:** `/Users/pjoseph/projects/murmur/docs/blender-assets-reconnect.md` (updated and pushed to `main` in `murmur`).

## MCP Tools & CLI Helpers

- `search_free_assets(query, kind="any", sources=None, limit=8)` — searches Poly Haven, ambientCG, and BlenderKit (free assets only).
- `download_free_asset(source, asset_id, resolution="1k")` — downloads into the verified cache and returns local path, license, attribution, and reviewable `blender_python`.
- `list_cached_assets(query="", kind="any", sources=None)` — offline listing of verified assets currently stored in the local cache (skips tampered/mismatched manifests).
- **CLI script:** `./deployment/list-assets.py` lists cached assets directly on the host without Docker or network access (supports positional query, `-s/--source`, `-k/--kind`, `--paths`, `--json`).

## Common Commands

```sh
export ASSET_CACHE_DIR=/Volumes/BlenderAssetsMCP/cache

# List downloaded assets on the host
./deployment/list-assets.py
./deployment/list-assets.py -s polyhaven -k model --paths

# Rebuild and restart the server after code changes
docker compose -p blender-assets-trial build server
docker compose -p blender-assets-trial up -d --no-build --wait --wait-timeout 25 server

# Run two-client stdio smoke test (add --online to also query Poly Haven)
python3 deployment/smoke.py

# Stop both containers (disconnect clients first)
docker compose -p blender-assets-trial --profile server down
```

## Security & Operational Notes

- Application-level HTTPS host allowlist is enforced in `src/blender_assets_mcp/common.py` (`ALLOWED_HOSTS`) independently of the firewall sidecar.
- Keep Blender automatic Python execution disabled (`--disable-autoexec`); review any generated `blender_python` and third-party `.blend` files before use.
- See [deployment/README.md](deployment/README.md) for full firewall, mount-permission, and VPN verification procedures.
