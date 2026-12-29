#!/bin/sh
# Shared stdio launcher. Never silently fall back to an unmounted host directory.
set -eu
: "${ASSET_CACHE_DIR:?ASSET_CACHE_DIR must name the dedicated mounted cache}"
case "$ASSET_CACHE_DIR" in
    /Volumes/*/cache) ;;
    *) echo "Asset cache must be /Volumes/<volume>/cache" >&2; exit 1 ;;
esac
volume=${ASSET_CACHE_DIR%/cache}
if ! /sbin/mount | /usr/bin/grep -F " on $volume (" >/dev/null || [ ! -d "$ASSET_CACHE_DIR" ]; then
    echo "Dedicated asset volume is not mounted: $volume" >&2
    exit 1
fi
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
compose() {
    /usr/local/bin/docker compose -p blender-assets-trial --project-directory "$project_dir" \
        -f "$project_dir/compose.yaml" "$@"
}

# Clients can start together at login. Serialize Compose creation, not sessions.
lock="${TMPDIR:-/tmp}/blender-assets-$(id -u).lock"
tries=0
until /usr/bin/shlock -f "$lock" -p "$$"; do
    tries=$((tries + 1))
    if [ "$tries" -ge 150 ]; then
        echo "Timed out waiting for $lock" >&2
        exit 1
    fi
    sleep 0.2
done
trap 'rm -f "$lock"' EXIT
compose up -d --no-build --wait --wait-timeout 25 server >&2
server_id=$(compose ps -q server)
rm -f "$lock"
trap - EXIT
exec /usr/local/bin/docker exec -i "$server_id" /app/.venv/bin/python -m blender_assets_mcp.shared connect
