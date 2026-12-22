"""Local-only MCP client. Never submits screen content to a model."""
import tempfile,shutil,sys, json, math, time, subprocess, select, base64, re, os, fcntl
from pathlib import Path
from contextlib import ExitStack
here=Path(__file__).resolve().parent
root=here.parents[1]
deps=Path(os.getenv('TAPVEO_HOME',root/'deps')).expanduser()
if not deps.exists() and 'TAPVEO_HOME' not in os.environ:
    deps=next((p/'new-chat' for p in root.parents if (p/'new-chat/tapveo').is_dir()),deps)
binary=deps/'tapveo/host/target/release/iphone-mcp'
conf=Path.home()/'.config/iphone-mcp'

def require(ok,reason):
    if not ok:raise RuntimeError(reason)
class Process:
    def __init__(self,stack,*args):
        self.p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        stack.callback(self.close)
    def close(self):
        self.p.stdin.close()
        try:self.p.wait(timeout=2)
        except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
    def send(self,line):
        self.p.stdin.write(line.encode()+b'\n'); self.p.stdin.flush()
    def read(self):
        require(select.select([self.p.stdout],[],[],75)[0],'本地进程响应超时，停止')
        line=self.p.stdout.readline()
        require(line,'本地进程已退出')
        return json.loads(line)
class Client(Process):
    seq=0
    def start(self):
        self.rpc('initialize',dict(protocolVersion='2025-03-26',capabilities={},clientInfo=dict(name='local-flow',version='1.0')))
        self.send(json.dumps(dict(jsonrpc='2.0',method='notifications/initialized')))
    def rpc(self,method,params):
        self.seq+=1
        self.send(json.dumps(dict(jsonrpc='2.0',id=self.seq,method=method,params=params)))
        while True:
            r=self.read()
            if r.get('id')==self.seq:break
        require('result' in r,str(r.get('error','RPC error'))[:250])
        return r['result']
    def tool(self,tool_name,/,**kw):
        r=self.rpc('tools/call',dict(name=tool_name,arguments=kw))
        parts=r['content']
        if r.get('isError'):raise RuntimeError(parts[0].get('text','MCP error')[:300])
        if tool_name=='screenshot':return next(p['data'] for p in parts if p['type']=='image')
        return json.loads(parts[0]['text'])

def blockers(rows):
    return [k for k in ('验证码','确认支付','付款','登录','授权','购买')
            if any(r['confidence']>=.25 and k in re.sub(r'\s+','',r['text']) for r in rows)]

def classify(rows):
    items=[(re.sub(r'\s+','',r['text']),r['x'],r['y']) for r in rows if r['confidence']>=.25]
    words={t for t,x,y in items}
    def has(k):return any(k in w for w in words)
    def target(keys,x1,x2,y1,y2):
        found=[(round(x*430),round(y*932)) for t,x,y in items if t in keys and x1<x<x2 and y1<y<y2]
        if not found or any(math.dist(a,b)>5 for a in found for b in found):return None
        return found[0]
    if blockers(rows):return '需人工处理',None
    if len(words & set('123456789'))>=4 and words & {'AC','%','C'}:return '计算器',None
    nav={t for t,x,y in items if y>.83}
    if len(nav & {'微信','通讯录','发现','我'})>=3:return '微信主界面',None
    if len(nav & {'首页','朋友','消息','我','商城'})>=3 and words & {'推荐','同城','精选'}:return '短视频首页',None
    markers=sum(has(k) for k in ('签到日历','签到任务','签到成就','连续签到','补签卡'))
    if markers>=2 and '__smzdm_badge__' not in words:
        if any(has(k) for k in ['今日已签到','今日已领取','签到成功','领取成功','今日已签']):return '今日已完成',None
        return '签到页',target({'点击领取','立即签到','点击签到','签到领金币'},.22,.78,.065,.34)
    if len({t for t,x,y in items if y>.80} & {'我的','好价','关注','发布','爆料'})>=2 and any(has(k) for k in ('排行榜','推荐','什么值得买','好价精选')):
        if '__smzdm_badge__' in words:
            return '值得买首页',(402,87)
        return '值得买首页',target({'签到','去签到'},.89,.985,.066,.122)
    if '什么值得买' in words and len(words)>=6:
        app=target({'什么值得买'},.04,.96,.13,.89)
        if app and len(words & {'设置','照片','抖音','美团','微信','飞书','工具','日历','文件夹','钱包','QQ','日常'})>=3:
            return '主屏幕',(app[0],app[1]-43)
    return '未知页面',None

def scan(reader,data):
    reader.send(data)
    rows=reader.read()
    require(rows is not None,'本地 Vision OCR 不可用或分辨率不符，未执行后续动作')
    return rows

def flow(m,reader,execute):
    info=m.tool('screen_info')
    require(info.get('closed_loop') and info.get('calibrated') and info.get('route')=='usb' and info.get('screen_pt')==[430,932],'检查 USB、校准和闭环，若设备占用请退出 Codex')
    seen=set()
    allowed={'主屏幕','值得买首页','签到页'}
    for step in range(4):
        last=None
        for attempt in range(5):
            rows=scan(reader,m.tool('screenshot',fresh=True,max_side=1080))
            page,xy=classify(rows)
            if page!='需人工处理' and '签到页' in seen and any(re.sub(r'\s+','',r['text']) in ('领取成功','签到成功','今日已签到') for r in rows):page,xy='今日已完成',None
            if page=='今日已完成':print('页面确认今日签到或奖励已完成');return
            print('识别',page,'目标',xy,'图标匹配',any(r['text']=='__smzdm_badge__' for r in rows),flush=True)
            if not execute:print('只读识别',page,'目标',xy,'文本块',len(rows));return
            if page=='需人工处理':
                print('触发词',','.join(blockers(rows)),'只读复查，不点击',flush=True)
                last=None
                if not seen or attempt==4:raise RuntimeError('需要人工处理，未确认签到')
                time.sleep(.65)
                continue
            if page in allowed and xy and last and page==last[0] and math.dist(xy,last[1])<=5:break
            last=(page,xy) if xy else None
            time.sleep(.32)
        else:raise RuntimeError('没有稳定且唯一的目标或未见成功提示，停在'+page+'，不重复点击')
        require(page not in seen and page in allowed,'页面未按预期切换')
        print('准备校验前台',page,xy,flush=True)
        m.tool('foreground_capture',name='localcheck',from_last_screenshot=True)
        m.tool('tap',x=xy[0],y=xy[1],expect='localcheck')
        print('点击已返回，等待页面确认',flush=True)
        seen.add(page)
        allowed={'主屏幕':{'值得买首页','签到页'},'值得买首页':{'签到页'},'签到页':set()}[page]
        m.tool('wait_change',timeout_ms=2300,settle_ms=220)
    raise RuntimeError('超出步骤上限')
def main(mode):
    os.umask(0o077)
    with ExitStack() as st:
        lock=st.enter_context((here/'run.lock').open('a'))
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        reader=Process(st,here/'reader')
        if mode in ('selftest','checkin','inspect'):
            rows=scan(reader,base64.b64encode((here.parent/'fixtures/reference.png').read_bytes()).decode())
            require(classify(rows)[0]=='计算器','离线计算器图像自检失败')
            print('Vision 自检通过')
            if mode=='selftest':return
        tmp=Path(st.enter_context(tempfile.TemporaryDirectory(prefix='checkin-')))
        cfg=(conf/'config.toml').read_text()
        require('outer_diameter_pt = 26.0' in cfg and '[vision.detector.ring]' in cfg,'需要已校准的 26 pt 红环')
        cfg,n=re.subn(r'(?m)^hue_deg = .*$', 'hue_deg = [335.0, 9.0]',cfg)
        require(n==1,'未能加载红环色域')
        (tmp/'config.toml').write_text(cfg)
        shutil.copy(conf/'motion.toml',tmp/'motion.toml')
        m=Client(st,binary,'--config-dir',tmp,'--tcp','iphone-mcp.local:7777','--token-file',conf/'token','mcp')
        m.start()
        start=time.monotonic()
        try:flow(m,reader,mode=='checkin')
        finally:print('本地流程秒数',round(time.monotonic()-start,2),'MCP请求数',m.seq-1)
if __name__=='__main__':
    try:main(sys.argv[1] if len(sys.argv)>1 else 'inspect')
    except Exception as e:print('已停止',str(e));sys.exit(1)
