#!/bin/bash
set -eu
cd "$(dirname "$0")"
echo '请先退出 Codex 释放设备连接，保持投屏，关闭停留控制。'
echo "仅识别当前页面，不点击。准备好后按回车。"
read -r
exec /usr/bin/python3 -B -u work/local/flow.py inspect
