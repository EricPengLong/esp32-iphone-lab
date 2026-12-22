import flow as f
from unittest.mock import Mock
from pathlib import Path
import json
f.time.sleep=lambda t:None
def items(*labels):
 return [dict(text=t,confidence=.9,x=x,y=y) for t,x,y in labels]
home=items(('我的',.7,.94),('好价',.4,.94),('排行榜',.23,.15),('签到',.93,.098))
sign=items(('连续签到',.5,.1),('签到任务',.4,.35),('签到日历',.87,.34),('点击领取',.57,.16))
done=items(('领取成功',.5,.4))
assert f.classify(json.loads((f.here.parent/'fixtures/ocr.json').read_text()))[0]=='计算器'
def test(pages,ntaps,ok):
 reader=Mock();reader.read.side_effect=pages
 class M:
  taps=0
  def tool(self,n,**kw):
   if n=='screen_info':return dict(route='usb',screen_pt=[430,932],calibrated=True,closed_loop=True)
   if n=='tap':
    assert kw['expect']=='localcheck'
    self.taps+=1
   if n=='screenshot':return 'local'
 m=M()
 try:f.flow(m,reader,True)
 except RuntimeError:assert not ok
 else:assert ok
 assert m.taps==ntaps
test([home,home,sign,sign,done],2,True)
test([sign+items(('今日已签到',.5,.3))],0,True)
test([home+items(('签到',.93,.11))]*5,0,False)
test([home]*7,1,False)
test([sign+items(('登录',.5,.3))],0,False)
test([[]]*5,0,False)
test([None],0,False)
print('flow tests passed')
badge=home[:-1]+items(('__smzdm_badge__',.935,.094))
assert f.classify(badge)==('值得买首页',(402,87))
test([badge,badge,sign,sign,done],2,True)
test([badge+items(('登录',.5,.6))],0,False)
test([items(('__smzdm_badge__',.935,.094))]*5,0,False)
print('badge tests passed')
# Exercise the real Client.tool argument binding and serialization, mocking only RPC.
class Replay(f.Client):
 def __init__(self): self.calls=[]
 def rpc(self,method,params):
  assert method=='tools/call'
  self.calls.append(params)
  if params['name']=='screenshot':return {'content':[dict(type='image',data='local')]}
  data=dict(route='usb',screen_pt=[430,932],calibrated=True,closed_loop=True) if params['name']=='screen_info' else {}
  return {'content':[dict(type='text',text=json.dumps(data))]}
client=Replay()
reader=Mock()
reader.read.side_effect=[badge,badge,sign,sign,done]
f.flow(client,reader,True)
assert client.calls[3]==dict(name='foreground_capture',arguments=dict(name='localcheck',from_last_screenshot=True))
assert client.calls[4]==dict(name='tap',arguments=dict(x=402,y=87,expect='localcheck'))
assert sum(c['name']=='tap' for c in client.calls)==2
print('Client.tool regression passed')
blocked=items(('登录',.5,.5))
test([badge,badge,blocked,sign,sign,done],2,True)
test([badge,badge]+[blocked]*5,1,False)
print('transition tests passed')
for title,labels in [('微信主界面',['微信','通讯录','发现','我']),('短视频首页',['首页','朋友','消息','推荐']),('未知页面',['我','消息']),('需人工处理',['微信','通讯录','发现','登录'])]:
 assert f.classify(items(*[(v,.5,.95) for v in labels]))==(title,None)
print('page tests passed')
