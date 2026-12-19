#!/usr/bin/env bash
# 开工前检查环境。每一项不就绪时会打印怎么装。
# Windows/Git Bash 适配 2026-11-27：zsh→bash，PY 用系统 python，路径改本机。
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SK="$(cd "$SCRIPT_DIR/.." && pwd)"
FAIL=0
ok() { echo "OK   $1"; }
bad() { echo "FAIL $1"; FAIL=1; }
which ffmpeg >/dev/null && which ffprobe >/dev/null && ok "ffmpeg" || bad "ffmpeg（本机已有，检查 PATH）"
which node >/dev/null && ok "node $(node -v)" || bad "node（本机已有，检查 PATH）"
PY="$(command -v python)"
if $PY -c "import numpy, PIL, scipy, skimage, fontTools, brotli" 2>/dev/null; then ok "Python 依赖 numpy/PIL/scipy/skimage/fontTools/brotli ($PY)"
else bad "Python 依赖缺失：pip install -i https://mirrors.aliyun.com/pypi/simple/ numpy pillow scipy scikit-image fonttools brotli"; fi
$PY -c "import faster_whisper" 2>/dev/null && ok "faster-whisper（生词卡逐词对时）" || echo "· 没有 faster-whisper：能做，但生词卡时间只能估算"
HF_CACHE="${HF_HOME:-$HOME/.cache/huggingface}/hub"
ls "$HF_CACHE" 2>/dev/null | grep -qi whisper && ok "whisper 模型已缓存" || echo "· whisper small 模型第一次运行时会自动下载（约 460 MB）"
CTV="$(bash "$SCRIPT_DIR/renderer_path.sh")" && ok "渲染器 ($CTV)" || bad "渲染器路径检查失败"
LIB="${CTV_SOUND_LIB:-$HOME/Documents/Codex/素材库/code-to-video-sounds}"
[[ -f "$LIB/catalog.json" ]] && ok "音效库" || bad "音效库不在 $LIB（python $CTV/scripts/sound_library.py fetch）"
PW_CACHE="${LOCALAPPDATA:-$HOME/AppData/Local}/ms-playwright"
if [[ -d "$PW_CACHE" ]]; then
  echo "· playwright 浏览器缓存：$(ls -d "$PW_CACHE"/chromium-* 2>/dev/null | xargs -n1 basename | tr '\n' ' ')"
else
  echo "· 还没有 playwright 浏览器，new_project.sh 会自动下载"
fi
echo "· LibTV 要在会话里用 doctor 工具确认连通，并看一眼积分是否够（一个故事约 25～30 次出图 + 8 次配音）"
exit $FAIL
