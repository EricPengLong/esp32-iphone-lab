#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
exec > >(tee ring-test.log) 2>&1
trap 'echo "验证失败，未启用。请保留 ring-test.log。"' ERR
c="$HOME/.config/iphone-mcp"
b="../new-chat/tapveo/host/target/release/iphone-mcp"
d=$(mktemp -d "$c/vision.XXXXXX")
cp "$c/config.toml" "$d/original"
cp "$c/motion.toml" "$d/"
cp "$c/motion.toml" "$d/motion.original"
sed -e 's/^closed_loop = false/closed_loop = true/' -e '/^# \[vision.detector.ring\]/,/^# min_circularity/s/^# //' -e '/用户系统无/d' -e '/grey-disc matcher/d' "$d/original" > "$d/config.toml"
grep -q '^\[vision.detector.ring\]' "$d/config.toml"
echo "校准目录 ${d}。仅保留空白页面，测试帧保存到本机。"
mkdir "$d/frames"
export IPHONE_MCP_DUMP_DIR="$d/frames"
cp "$d/config.toml" "$d/run.toml"
printf '\n[vision.stability]\nwindow_ms = 350\nidle_ms = 600\ntimeout_ms = 4000\nmin_samples = 5\n' >> "$d/config.toml"
mkdir "$d/wake"
sed 's/^closed_loop = true/closed_loop = false/' "$d/original" > "$d/wake/config.toml"
cp "$d/motion.original" "$d/wake/motion.toml"
for round in 1 2 3; do
 echo "第 ${round} 次唤醒光标，仅移动至中心，不点击"
 for attempt in {1..61}; do
  if "$b" --config-dir "$d/wake" --tcp iphone-mcp.local:7777 --token-file "$c/token" move-to 215 466 > "$d/wake-$round.json" 2>"$d/wake-$round.log"; then
   break
  fi
  if ! grep -q 'TCP device busy' "$d/wake-$round.log" || [[ $attempt == 61 ]]; then
   cat "$d/wake-$round.log"; exit 1
  fi
  echo "请退出 Codex，正在等待控制通道"
  sleep 2
 done
 sleep 0.25
 export IPHONE_MCP_DUMP_DIR="$d/frames/cal-$round"
 mkdir "$IPHONE_MCP_DUMP_DIR"
 if "$b" --config-dir "$d" --tcp iphone-mcp.local:7777 --token-file "$c/token" calibrate vision --steps 2,5,10,20 > "$d/calibration.json" 2>"$d/calibration.log"; then
   cat "$d/calibration.json"
   break
 fi
 cp "$d/calibration.log" "$d/calibration-$round.log"
 cat "$d/calibration.log"
 if [[ $round == 3 ]] || ! grep -Fq 'pointer not found (mag 2, X)' "$d/calibration.log" || grep -q 'calib X mag' "$d/calibration.log"; then
  echo "校准失败，保留原配置"; exit 1
 fi
done
export IPHONE_MCP_DUMP_DIR="$d/frames"
cp "$d/config.toml" "$d/calibration.toml"
cp "$d/run.toml" "$d/config.toml"
echo "九点三轮，只移动，不点击。结果目录 $d"
/usr/bin/python3 -u - "$d" "$b" "$c" <<'PY'
import sys,json,time,subprocess,statistics,math
from pathlib import Path
d,b,c=sys.argv[1:]
d=Path(d)
points=[(x,y) for y in (175,466,757) for x in (86,215,344)]
orders=[range(9),[4,0,8,2,6,1,7,3,5],[7,2,3,8,1,6,5,0,4]]
def report(r,x,y,j):
    e=j.get('error_pt')
    valid=j.get('mode')=='closed_loop' and isinstance(e,(int,float)) and math.isfinite(e) and e>=0 and j.get('target')==dict(x=x,y=y) and j.get('observed') is not None
    print(f'{r}/3 ({x},{y}) 误差 {e if valid else "未定位"} pt 纠偏 {j.get("corrections")} 次', '通过' if valid and e<=3 else '未通过')
    return e if valid else None
errors=[]
for r,order in enumerate(orders,1):
    for i in order:
        x,y=points[i]
        name=f'{r}-{x}-{y}'
        import os
        folder=d/'frames'/name
        folder.mkdir()
        os.environ['IPHONE_MCP_DUMP_DIR']=str(folder)
        for attempt in range(61):
            p=subprocess.run([b,'--config-dir',str(d),'--tcp','iphone-mcp.local:7777','--token-file',c+'/token','move-to',str(x),str(y)],capture_output=True,text=True,timeout=60)
            (d/(name+'.log')).write_text(p.stderr)
            if not p.returncode: break
            if 'TCP device busy' not in p.stderr or attempt==60:
                sys.exit(p.stderr+'测试中断，未修改配置')
            if attempt%5==0: print('控制通道占用，请按 Command+Q 退出 Codex，保留投屏和终端。')
            time.sleep(2)
        (d/(name+'.json')).write_text(p.stdout)
        errors.append(report(r,x,y,json.loads(p.stdout)))
valid=sorted(e for e in errors if e is not None)
passed=sum(e<=3 for e in valid)
print(f'通过 {passed}/27，未定位 {27-len(valid)}')
if valid: print('有效样本误差 pt：平均 %.2f，中位数 %.2f，P95 %.2f，最大 %.2f'%(statistics.mean(valid),statistics.median(valid),valid[math.ceil(.95*len(valid))-1],max(valid)))
sys.exit(0 if passed==27 else 1)
PY
cmp "$d/original" "$c/config.toml"
cmp "$d/motion.original" "$c/motion.toml"
cp "$d/motion.toml" "$d/motion.new"
mv "$d/motion.new" "$c/motion.toml"
if ! mv "$d/config.toml" "$c/config.toml"; then cp "$d/motion.original" "$c/motion.toml"; exit 1; fi
echo "27 次全部通过，已启用闭环。备份在 ${d}/original。请重新打开 Codex。"
