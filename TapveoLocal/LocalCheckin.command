#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
echo '请先退出 Codex 释放设备连接，保持投屏，关闭停留控制。'
echo "仅运行一次什么值得买签到。请打开值得买首页或签到页。准备好后按回车。"
read -r
umask 077
date >> work/local/checkin.log
/usr/bin/python3 -B -u work/local/flow.py checkin 2>&1 | tee -a work/local/checkin.log
