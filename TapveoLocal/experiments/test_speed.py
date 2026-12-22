from pathlib import Path
import speed as lab,tempfile,shutil
old=lab.c
for err in [1,7]:
 with tempfile.TemporaryDirectory() as t:
  lab.c=Path(t)
  lab.root=lab.c
  (lab.root/'work').mkdir()
  for n in ('motion.toml','config.toml'):shutil.copy(old/n,lab.c/n)
  def fake(name,*args,**kw):
   if name=='calibration':
    with open(lab.d/'motion.toml','a') as f:f.write('# 40.0,40.0,')
   return dict(status={'route':'usb'},frames=120,sizes=[[498,1080]],fps=20,closed_loop=True,mode='closed_loop',timeouts=0,latency_ms={'n':12},points=[dict(verified_error_pt=err)]*12,wall_ms=dict(mean=4100,p95=5100),ok=36,failed=0,aborted=None,error_pt=dict(n=36,max=err))
  from unittest.mock import Mock
  lab.subprocess.run=Mock(return_value=Mock(returncode=0))
  lab.run=fake
  lab.main()
  assert ((old/'config.toml').read_bytes()==(lab.c/'config.toml').read_bytes())==(err>3)

import json
f=json.loads((Path(__file__).parent/'lab-gsrg8jp0/frames.json').read_text())
lab.time.sleep=lambda t:None
for state,ok in [('static',True),('live',True),('stalled',False),('no_frame_yet',False),('disconnected',False)]:
 lab.run=lambda *args:dict(state=state,stats=dict(frames_total=32 if ok else 0))
 try:lab.check_stream(f)
 except RuntimeError:assert not ok
 else:assert ok
try:lab.check_stream(dict(frames=5,sizes=[[1080,498]]))
except RuntimeError:pass
else:raise AssertionError()
print('stream checks passed')
