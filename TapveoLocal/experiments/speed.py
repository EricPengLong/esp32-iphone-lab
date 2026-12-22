import json,os,subprocess,shutil,time,tempfile,statistics,math,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
c=Path.home()/'.config/iphone-mcp'
b=root.parent/'new-chat/tapveo/host/target/release/iphone-mcp'
cal=root/'work/calhost/target/release/iphone-mcp'
def run(name,*args,exe=b):
    print(name,flush=True)
    for i in range(21):
        p=subprocess.run([exe,'--config-dir',d,'--tcp','iphone-mcp.local:7777','--token-file',c/'token',*args],capture_output=True,text=True,timeout=900)
        (d/(name+'.log')).write_text(p.stderr)
        if p.returncode and 'TCP device busy' in p.stderr and i<20:
            time.sleep(2);continue
        (d/(name+'.json')).write_text(p.stdout)
        if p.returncode:raise RuntimeError(p.stderr[-500:])
        return json.loads(p.stdout)
def check(cond,msg):
    if not cond:raise RuntimeError(msg)
def check_stream(f):
    if not f['frames'] or not f['sizes']:
        print('未采到连续画面，轻移指针检查投屏')
        for i in range(3):
            st=run('probe'+str(i),'stream-status','--probe')
            if st['state'] in ('live','static') and st['stats']['frames_total']>0:
                print('已确认投屏响应，静止画面不用于评估峰值帧率')
                return
            time.sleep(1)
        raise RuntimeError('三次主动探测都没有新帧，请检查屏幕镜像连接')
    check(f['sizes']==[[498,1080]],'竖屏分辨率与校准不符')
def summary(reports,bench):
    pts=[p for r in reports for p in r['points']]
    es=[p['verified_error_pt'] for p in pts if not p.get('error') and p.get('verified_error_pt') is not None]
    check(len(es)>0,'未取得独立验证')
    print('独立定位',len(es),'中位数',statistics.median(es),'P95',sorted(es)[math.ceil(.95*len(es))-1],'最大',max(es),'pt')
    print('移动耗时 ms',bench['wall_ms'],'失败数',bench['failed'])
    return (len(pts)==len(es)==36 and max(es)<=3 and all(r['mode']=='closed_loop' for r in reports)
        and bench['mode']=='closed_loop' and bench['ok']==36 and not bench['aborted'] and bench['failed']==0
        and bench['error_pt']['n']==36 and bench['error_pt']['max']<=3)
def main():
    global d
    d=Path(tempfile.mkdtemp(prefix='lab-',dir=root/'work'));print(d)
    for n in ('config.toml','motion.toml'):
        shutil.copy(c/n,d/n);shutil.copy(c/n,d/(n+'.original'))
    cfg=d/'config.toml'
    candidate=cfg.read_text().replace('outer_diameter_pt = 42.0','outer_diameter_pt = 26.0')
    check('outer_diameter_pt = 26.0' in candidate,'当前光标配置改变')
    cfg.write_text(candidate)
    s=run('status','status')
    check(s['status']['route']=='usb','请检查 USB')
    f=run('frames','frames','--seconds','6')
    print('采样 FPS',f['fps'],f['sizes'])
    check_stream(f)
    check(run('screen','screen-info')['closed_loop'],'闭环未启用')
    def snapshot(name):
        path=d/(name+'.png')
        subprocess.run([b,'--config-dir',d,'--tcp','iphone-mcp.local:7777','--token-file',c/'token','screenshot','--fresh','-o',path],check=True,timeout=60)
        return path if path.exists() else path.with_suffix('.jpg')
    ref=snapshot('reference')
    def verify(name):
        pic=snapshot(name)
        subprocess.run([root/'work/anchor',ref,pic],check=True)
    with open(d/'ocr.json','w') as out:
        if subprocess.run([root/'work/readscreen',ref],stdout=out).returncode:
            print('本机 OCR 不可用，仅做上下栏图像比对')
    verify('before')
    saved=d/'motion.toml.original'
    check(saved.is_file(),'找不到上次五档校准数据')
    check('[vision.detector.ring]' in candidate,'缺少红环配置')
    import re
    candidate=re.sub(r'(?ms)^\[vision.stability\].*?(?=^\[|\Z)','',candidate)
    cfg.write_text(candidate+'\n[vision.stability]\nwindow_ms = 400\nidle_ms = 560\ntimeout_ms = 4500\nmin_samples = 5\n')
    shutil.copy(saved,d/'motion.toml')
    print('复用五档校准，稳定窗口 400ms')
    run('center','move-to','215','230')
    check((d/'motion.toml').read_text().count('40.0,')>=2,'40 档未写入')
    shutil.copy(d/'motion.toml',d/'calibrated.toml')
    l=run('latency','latency','--runs','12')
    print('延迟 ms',l['latency_ms'],'超时',l['timeouts'])
    tests=[]
    for i in range(1,4):
        verify('page'+str(i))
        tests.append(run('accuracy'+str(i),'accuracy','--grid','3x4'))
    verify('before-bench')
    bench=run('bench','bench-move','--grid','3x4','--rounds','3','--detail')
    verify("after-bench")
    passed=summary(tests,bench)
    baseline=json.loads((Path(__file__).resolve().parent/'lab-7bmarc3x/bench.json').read_text())
    speed=bench['wall_ms']['mean']/baseline['wall_ms']['mean']
    print('平均移动耗时变化 %+.1f%%' % (100*(speed-1)))
    if speed>=1 or bench['wall_ms']['p95']>baseline['wall_ms']['p95']:
        print('未同时改善平均值并保持 P95，保留原配置');return
    if not passed or l['timeouts'] or l['latency_ms']['n']!=12:
        print('存在超标或超时，保留原配置');return
    for n in ('config.toml','motion.toml'):
        check((c/n).read_bytes()==(d/(n+'.original')).read_bytes(),'运行期间原配置改变，停止写入')
    def install(src,dest):
        with tempfile.NamedTemporaryFile(dir=c,delete=False) as tmp:tmp.write(src.read_bytes())
        os.replace(tmp.name,dest)
    install(d/'motion.toml',c/'motion.toml')
    try: install(cfg,c/'config.toml')
    except BaseException:
        install(d/'motion.toml.original',c/'motion.toml')
        raise
    print('已应用加速配置，原参数备份',d/'motion.toml.original')
if __name__=='__main__':main()
