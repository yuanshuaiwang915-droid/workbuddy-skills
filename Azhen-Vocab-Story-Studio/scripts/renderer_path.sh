#!/usr/bin/env bash
# 打印渲染器目录。显式指定的路径有误时，保留错误以便排查。
# Windows/Git Bash 适配 2026-11-27：zsh 语法转 bash。
set -eu
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SK="$(cd "$SCRIPT_DIR/.." && pwd)"
if [[ -n ${CTV:-} ]]; then
  if [[ -f "$CTV/scripts/render_page.mjs" ]]; then
    echo "$CTV"
    exit 0
  fi
  echo "CTV 指定的位置缺少 scripts/render_page.mjs：$CTV" >&2
  exit 1
fi
for dir in "$HOME/.codex/skills/code-to-video-studio" "$HOME/.claude/skills/code-to-video-studio" "$SK/renderer"; do
  if [[ -f "$dir/scripts/render_page.mjs" ]]; then
    echo "$dir"
    exit 0
  fi
done
echo "找不到渲染器，请重新下载含 renderer 目录的完整仓库，或设置 CTV。" >&2
exit 1
