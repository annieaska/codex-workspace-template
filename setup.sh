#!/usr/bin/env bash
# 首次初始化 Codex / Claude Code 工作环境：工作区目录、全局规则、Superpowers 默认开启、记忆检索。
# 用法：./setup.sh [工作区路径]（默认 ~/codex-workspace）。可重复运行；用户自己的文件不会被覆盖。
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
WS="${1:-$HOME/codex-workspace}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
CLAUDE_DIR="$HOME/.claude"
GUIDE="$CODEX_HOME/workspace-guide"
BM="$(command -v basic-memory || true)"
TODOS=()

ok()   { printf '  ✓ %s\n' "$*"; }
skip() { printf '  - %s\n' "$*"; }
todo() { TODOS+=("$*"); printf '  ! %s\n' "$*"; }
step() { printf '\n[%s]\n' "$*"; }

mkdir -p "$WS"
WS="$(cd "$WS" && pwd)"
case "$WS/" in
  "$REPO"/*) echo "工作区不能放在本模板仓库内：$WS" >&2; exit 1 ;;
esac

# 替换占位符后写入 dest。mode=managed：模板自有文件，直接更新；
# mode=user：用户会自己改的文件，已存在且不同则写到 dest.new，留给用户合并。
render() {
  local src=$1 dest=$2 mode=$3 tmp
  tmp="$(mktemp)"
  sed -e "s#{{GUIDE_DIR}}#$GUIDE#g" -e "s#{{WORKSPACE}}#$WS#g" -e "s#{{BASIC_MEMORY}}#$BM#g" "$src" > "$tmp"
  mkdir -p "$(dirname "$dest")"
  if [ ! -e "$dest" ]; then
    mv "$tmp" "$dest"; ok "创建 $dest"
  elif cmp -s "$tmp" "$dest"; then
    rm -f "$tmp"; skip "已是最新 $dest"
  elif [ "$mode" = managed ]; then
    mv "$tmp" "$dest"; ok "更新 $dest"
  else
    mv "$tmp" "$dest.new"; todo "$dest 已存在且有你的修改，新版本写在 $dest.new，请对比后手动合并"
  fi
}

# 追加一段 TOML 到 Codex 配置；以表头判断是否已存在，不改动已有内容。
append_toml() {
  local header=$1 body=$2 cfg="$CODEX_HOME/config.toml"
  mkdir -p "$CODEX_HOME"; touch "$cfg"
  if grep -qF "$header" "$cfg"; then
    skip "config.toml 已有 ${header}，保持不变"
  else
    printf '\n%s\n%s\n' "$header" "$body" >> "$cfg"; ok "config.toml 追加 $header"
  fi
}

step "1/6 工作区目录：$WS"
for d in \
  00_工作台/01_收件箱 01_业务运行 \
  02_项目/01_进行中 02_项目/02_暂停 02_项目/90_已结束 \
  03_知识库/01_领域知识 03_知识库/02_研究笔记 \
  04_能力库/02_SOP 04_能力库/03_提示词 04_能力库/04_模板 \
  05_确认记录 06_系统说明 \
  07_记忆库/00_治理规则 07_记忆库/01_事件记忆 07_记忆库/02_项目记忆 07_记忆库/03_主题记忆 07_记忆库/04_蒸馏卡片 \
  99_临时; do
  mkdir -p "$WS/$d"
done
ok "目录骨架就绪"
render "$REPO/templates/workspace/AGENTS.md" "$WS/AGENTS.md" user
render "$REPO/templates/workspace/CLAUDE.md" "$WS/CLAUDE.md" user
render "$REPO/templates/workspace/gitignore" "$WS/.gitignore" user
render "$REPO/templates/PROJECT.template.md" "$WS/04_能力库/04_模板/PROJECT.template.md" user
render "$REPO/templates/memory/README.md" "$WS/07_记忆库/README.md" user
render "$REPO/templates/memory/记忆模板.md" "$WS/07_记忆库/00_治理规则/记忆模板.md" user
if [ -d "$WS/.git" ]; then
  skip "工作区已是 Git 仓库"
elif command -v git >/dev/null; then
  git -C "$WS" init -q && ok "工作区初始化为 Git 仓库（未提交，只用私有远端）"
fi

step "2/6 指南文档：$GUIDE"
for f in "$REPO"/docs/*.md; do
  render "$f" "$GUIDE/$(basename "$f")" managed
done

step "3/6 全局规则"
render "$REPO/AGENTS.md" "$CODEX_HOME/AGENTS.md" user
mkdir -p "$CLAUDE_DIR"
if [ ! -e "$CLAUDE_DIR/CLAUDE.md" ]; then
  printf '@%s\n' "$CODEX_HOME/AGENTS.md" > "$CLAUDE_DIR/CLAUDE.md"; ok "创建 $CLAUDE_DIR/CLAUDE.md（引用 Codex 全局规则）"
elif grep -qF "@$CODEX_HOME/AGENTS.md" "$CLAUDE_DIR/CLAUDE.md"; then
  skip "$CLAUDE_DIR/CLAUDE.md 已引用全局规则"
else
  todo "在 $CLAUDE_DIR/CLAUDE.md 开头加一行 @$CODEX_HOME/AGENTS.md，让 Claude Code 共用同一份规则"
fi

step "4/6 Superpowers 默认开启"
append_toml '[plugins."superpowers@openai-curated"]' 'enabled = true'
if python3 -I - "$CLAUDE_DIR/settings.json" <<'PY'
import json, os, sys
path, key = sys.argv[1], "superpowers@claude-plugins-official"
data = {}
if os.path.exists(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
plugins = data.setdefault("enabledPlugins", {})
if key in plugins:
    print(f"  - settings.json 已有 {key}={json.dumps(plugins[key])}，保持不变")
    sys.exit(0)
plugins[key] = True
with open(path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print(f"  ✓ settings.json 启用 {key}")
PY
then :; else
  todo "$CLAUDE_DIR/settings.json 不是合法 JSON，请手动在 enabledPlugins 里加 \"superpowers@claude-plugins-official\": true"
fi
todo "首次打开 Codex 输入 /plugins 确认 Superpowers 已安装（未装则搜索 superpowers → Install Plugin）"
todo "首次打开 Claude Code 输入 /plugin 确认 superpowers 已启用（未装则 /plugin install superpowers@claude-plugins-official）"

step "5/6 记忆检索（Basic Memory）"
if [ -z "$BM" ]; then
  todo "未找到 basic-memory：先 brew install uv && uv tool install basic-memory，再重新运行 ./setup.sh \"$WS\""
else
  for f in env.sh run_mcp.sh sync_memory.sh sync_projection.py; do
    render "$REPO/scripts/memory/$f" "$WS/.basic-memory/$f" managed
  done
  chmod +x "$WS/.basic-memory/run_mcp.sh" "$WS/.basic-memory/sync_memory.sh"
  (
    . "$WS/.basic-memory/env.sh"
    mkdir -p "$BASIC_MEMORY_CONFIG_DIR" "$BASIC_MEMORY_HOME"
    if "$BM" project list 2>/dev/null | grep -q 'workspace-memory'; then
      echo "  - 记忆项目 workspace-memory 已注册"
    else
      "$BM" project add workspace-memory "$BASIC_MEMORY_HOME" >/dev/null && echo "  ✓ 注册记忆项目 workspace-memory"
    fi
  )
  "$WS/.basic-memory/sync_memory.sh" --force | sed 's/^/  ✓ /'
  append_toml '[mcp_servers.basic-memory]' "command = \"$WS/.basic-memory/run_mcp.sh\"
enabled_tools = [\"search_notes\", \"read_note\"]"
  if ! command -v claude >/dev/null; then
    skip "未安装 Claude Code，跳过其记忆 MCP 配置"
  elif claude mcp get basic-memory >/dev/null 2>&1; then
    skip "Claude Code 已配置 basic-memory"
  else
    claude mcp add basic-memory -s user -- "$WS/.basic-memory/run_mcp.sh" >/dev/null && ok "Claude Code 添加 basic-memory MCP"
  fi
fi

step "6/6 客户端检查"
if command -v codex >/dev/null; then ok "codex 已安装：$(codex --version 2>/dev/null | head -1)"
else todo "未在 PATH 找到 codex 命令：用 Codex App 即可；需要命令行时 npm install -g @openai/codex"; fi
if command -v claude >/dev/null; then ok "claude 已安装"
else skip "未安装 Claude Code（可选）"; fi

printf '\n完成。工作区：%s\n' "$WS"
if [ ${#TODOS[@]} -gt 0 ]; then
  printf '\n还需要你手动做：\n'
  for t in "${TODOS[@]}"; do printf '  - %s\n' "$t"; done
fi
printf '\n下一步：在 Codex（或 Claude Code）里打开 %s，发一句“介绍一下这个工作区的规则和目录”。\n' "$WS"
