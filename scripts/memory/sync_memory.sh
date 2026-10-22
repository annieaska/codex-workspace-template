#!/bin/sh
# 07_记忆库 → 投影 → Basic Memory 索引。投影无变化时直接退出；--force 强制重建。
set -eu
. "$(dirname "$0")/env.sh"

SOURCE="{{WORKSPACE}}/07_记忆库"
PROJECTION="$BASE/projection"
MANIFEST="$PROJECTION/index-manifest.json"
LOCK="$BASE/runtime/sync-memory.lock"
# reindex 会往投影文件写入 permalink，所以用投影前的哈希判断有无变化
STAMP="$BASE/runtime/projection.sha256"

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }

mkdir -p "$BASE/runtime"
if ! mkdir "$LOCK" 2>/dev/null; then
    log "skip: 另一次同步正在进行"
    exit 0
fi
PROBE="$(mktemp -d)"
trap 'rm -rf "$PROBE"; rmdir "$LOCK" 2>/dev/null || true' EXIT

# 先投影到临时目录比对，避免无变化时重写真实投影
python3 -I "$BASE/sync_projection.py" --source "$SOURCE" \
    --destination "$PROBE/projection" --manifest "$PROBE/manifest.json" >/dev/null

HASH="$(cd "$PROBE/projection" && find . -type f -name '*.md' -print0 | LC_ALL=C sort -z \
    | xargs -0 shasum -a 256 | shasum -a 256 | cut -d' ' -f1)"
if [ "${1:-}" != "--force" ] && [ -d "$PROJECTION" ] && [ "$(cat "$STAMP" 2>/dev/null)" = "$HASH" ]; then
    log "skip: 投影无变化"
    exit 0
fi

python3 -I "$BASE/sync_projection.py" --source "$SOURCE" \
    --destination "$PROJECTION" --manifest "$MANIFEST" >/dev/null
# 增量扫描可能漏掉投影新增的文件，所以用 --full
"$BM" reindex --full --project workspace-memory >/dev/null 2>&1
echo "$HASH" > "$STAMP"
log "synced: $(find "$PROJECTION" -name '*.md' | wc -l | tr -d ' ') 篇已投影并重建索引；排除原因见 $MANIFEST"
