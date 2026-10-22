#!/bin/sh
# Codex / Claude Code 通过此脚本启动只读记忆 MCP。
set -eu
. "$(dirname "$0")/env.sh"
exec "$BM" mcp --transport stdio --project workspace-memory
