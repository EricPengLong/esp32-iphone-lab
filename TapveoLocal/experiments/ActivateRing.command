#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
c="$HOME/.config/iphone-mcp"
d="$c/vision.ZYRMky"
b="../new-chat/tapveo/host/target/release/iphone-mcp"
if cmp -s "$c/config.toml" "$d/run.toml" && cmp -s "$c/motion.toml" "$d/motion.toml"; then echo "已经启用，请重启 Codex"; exit 0; fi
cmp "$d/original" "$c/config.toml"
cmp "$d/motion.original" "$c/motion.toml"
grep -qx 'closed_loop = true' "$d/run.toml"
grep -Fxq '[vision.detector.ring]' "$d/run.toml"
grep -qx 'calibrated = true' "$d/motion.toml"
u=$(mktemp -d "$c/backup.XXXXXX")
cp -p "$c/config.toml" "$c/motion.toml" "$u/"
echo "原配置备份 $u"
cp "$d/run.toml" "$u/newconfig"
cp "$d/motion.toml" "$u/newmotion"
rollback(){ cp -p "$u/config.toml" "$u/motion.toml" "$c/"; echo '已恢复原配置'; }
trap rollback ERR
mv "$u/newmotion" "$c/motion.toml"
mv "$u/newconfig" "$c/config.toml"
cmp "$d/run.toml" "$c/config.toml"
cmp "$d/motion.toml" "$c/motion.toml"
"$b" --config-dir "$c" calibrate show > "$u/check.txt"
trap - ERR
echo "已启用红环视觉闭环。请按 Command+Q 完全退出 Codex，再重新打开。"
