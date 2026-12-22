#!/bin/bash
set -eu
cd "$(dirname "$0")/work/arena"
bin=target/release/arena
case "${1:-demo}" in
demo)
 mkdir -p frames
 swift -module-cache-path "${TMPDIR:-/tmp}/arena-cache" extract.swift >/dev/null
 "$bin" demo
 "$bin" mock
 ;;
watch) "$bin" watch ;;
probe) echo '请确认关闭停留控制，空白页，USB 已连接，仅左右微移。输入 MOVE 开始'; read -r ok; [[ "$ok" == MOVE ]] && "$bin" probe ;;
*) echo '支持 demo / watch / probe'; exit 1;;
esac
