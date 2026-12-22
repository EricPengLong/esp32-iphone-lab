#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
root="$PWD"
if ! /usr/sbin/lsof -nP -iTCP:7123 -sTCP:LISTEN >/dev/null; then
 (cd ../new-chat; exec bash "$root/work/mirror60.sh") > work/mirror60.log 2>&1 &
 pid=$!
 trap 'kill "$pid" 2>/dev/null || true' EXIT
 sleep 2
 kill -0 "$pid" || { tail work/mirror60.log; exit 1; }
else
 echo "沿用已有投屏进程，不改变其帧率上限。"
fi
echo "退出 Codex（Command+Q），在 iPhone 屏幕镜像选择 iphone-mcp-PC。"
echo "打开计算器，保持竖屏，关闭停留控制。只移动，不点击。准备好后按回车。"
read -r
/usr/bin/python3 -u work/speed.py || { echo "测试未完成，请查看最近的 lab 目录日志"; exit 1; }
if [[ -n "${pid:-}" ]]; then echo "完成。可重开 Codex，保留本窗口维持投屏。"; wait "$pid"; fi
