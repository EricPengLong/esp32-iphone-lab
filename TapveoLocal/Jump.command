#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
echo '微信跳一跳 · 本地连续模式 · 无分数和跳数上限'
echo '请保持游戏在前台、投屏和辅助触控开启、停留控制关闭。Ctrl+C 停止。'
echo '3 秒后检查投屏，等棋盘稳定后自动开始。'
sleep 3
/usr/bin/python3 -B -u work/local/jump.py --continuous 2>&1 | tee work/local/jump-continuous.log
