#!/usr/bin/env bash
# 一键生成：导出音频事件 → 合成音频 → 逐帧渲染并合成 MP4（out/ai-1000-math.mp4）
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
node -e "const T=require('./timeline.js');require('fs').writeFileSync('out/events.json',JSON.stringify({duration:T.DURATION,events:T.audioEvents()}))"
python3 audio.py
NODE_PATH="$(npm root -g)" node render.cjs
