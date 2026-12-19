#!/usr/bin/env bash
# 新建一个生词故事项目：目录、动画引擎、字体、依赖一次放好。
# 用法：bash new_project.sh 项目目录 [16:9|9:16]
# Windows/Git Bash 适配 2026-11-27：zsh 语法转 bash，playwright 缓存路径改本机。
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SK="$(cd "$SCRIPT_DIR/.." && pwd)"
P="${1:?用法：bash new_project.sh 项目目录 [16:9|9:16]}"
ASP="${2:-16:9}"
if [[ "$ASP" != "16:9" && "$ASP" != "9:16" ]]; then
  echo "画幅只支持 16:9 或 9:16"; exit 1
fi
mkdir -p "$P"/{page,lib,web,build,成片} "$P"/assets/{raw,bg,cut,voice,fonts}
cp "$SK"/assets/engine/{engine.js,demo.js,fx.js} "$P/lib/"
cp "$SK"/assets/engine/index.html "$P/page/index.html"
[[ -f "$P/page/story.js" ]] || sed "s/^const ASPECT = \"16:9\";/const ASPECT = \"$ASP\";/" "$SK/assets/engine/story-skeleton.js" > "$P/page/story.js"
echo "$ASP" > "$P/page/aspect.txt"
cp -R "$SK/assets/fonts/ChillRoundGothic" "$P/assets/fonts/"
[[ -f "$P/assets/urls.txt" ]] || printf '# 每行：名字 网址。B 开头是背景，C 开头是绿幕角色图\n' > "$P/assets/urls.txt"
cd "$P"
[[ -f package.json ]] || npm init -y >/dev/null
# playwright 版本要和本机已下载的 chromium 对上；Windows 缓存在 LOCALAPPDATA/ms-playwright
PWV=""
PW_CACHE="${LOCALAPPDATA:-$HOME/AppData/Local}/ms-playwright"
if [[ -d "$PW_CACHE" ]]; then
  for d in "$PW_CACHE"/chromium-*; do
    [[ -e "$d" ]] || continue
    base="$(basename "$d")"
    case "$base" in
      chromium-1134) PWV=1.47.2;; chromium-1140) PWV=1.48.2;;
      chromium-1148) PWV=1.49.1;; chromium-1161) PWV=1.50.1;; chromium-1169) PWV=1.51.1;;
    esac
  done
fi
if [[ -n "$PWV" ]]; then npm i gsap@3.13.0 "playwright@$PWV" @fontsource/fraunces >/dev/null 2>&1
else npm i gsap@3.13.0 playwright @fontsource/fraunces >/dev/null 2>&1 && npx playwright install chromium; fi
echo "项目已建好：$P（画幅 $ASP，playwright ${PWV:-最新版}）"
echo "下一步：把提纲里的旁白写进 assets/narration.json，出图后把网址写进 assets/urls.txt"
