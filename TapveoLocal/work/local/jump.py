"""Local Jump Jump runner. No network model calls."""
import re, shutil, tempfile, socket, itertools, os, base64, fcntl, json, subprocess, sys, time
from contextlib import ExitStack
from flow import Client, deps, binary, conf, here, require

detector = here.parents[1] / 'bin/jump'

def fixed_config(stack):
    # Isolate the game profile from ordinary MCP sessions.
    folder = type(conf)(stack.enter_context(tempfile.TemporaryDirectory(prefix='jump-fixed-')))
    cfg = (conf/'config.toml').read_text()
    section = re.search(r'(?ms)^\[tap\][^\n]*\n(.*?)(?=^\[|\Z)', cfg)
    require(section, '找不到 tap 配置')
    body = re.sub(r'(?m)^[ \t]*probe[ \t]*=.*$', '', section[1])
    cfg = cfg[:section.start(1)] + 'probe = "on_doubt"\n' + body + cfg[section.end(1):]
    (folder/'config.toml').write_text(cfg)
    shutil.copyfile(conf/'motion.toml',folder/'motion.toml')
    return folder

def wait_mirror(stack):
    receiver = None
    prompted = False
    while True:
        try:
            sock = socket.create_connection(('127.0.0.1',7123), timeout=2)
        except ConnectionRefusedError:
            if receiver is None:
                print('正在启动 UxPlay 接收器')
                log = stack.enter_context((here/'jump-mirror.log').open('w'))
                receiver = subprocess.Popen(['/bin/bash',here.parent/'mirror60.sh'],
                    cwd=deps, stdout=log, stderr=subprocess.STDOUT)
                def cleanup():
                    if receiver.poll() is None:
                        receiver.terminate()
                        try: receiver.wait(timeout=3)
                        except subprocess.TimeoutExpired: receiver.kill();receiver.wait()
                stack.callback(cleanup)
            elif receiver.poll() is not None:
                raise RuntimeError('UxPlay 已退出，请检查 '+str(here/'jump-mirror.log'))
            time.sleep(1)
        else:
            with sock:
                try:
                    data=bytearray()
                    deadline=time.monotonic()+3
                    while len(data)<4000000 and time.monotonic()<deadline:
                        chunk=sock.recv(65536)
                        if not chunk:break
                        data.extend(chunk)
                        start=data.find(b'\xff\xd8')
                        if start>=0 and data.find(b'\xff\xd9',start+2)>=0:
                            print('已收到投屏画面，正在检查设备和棋盘')
                            return
                except (socket.timeout,ConnectionResetError):
                    pass
            time.sleep(.4)
        if not prompted:
            print('等待画面，请在 iPhone 控制中心 → 屏幕镜像 → iphone-mcp-PC，然后返回跳一跳。')
            prompted=True

class GameOver(RuntimeError):
    pass

def save_board(m):
    raw=getattr(m,'jump_before',None)
    if not isinstance(raw,bytes):return
    try:
        with tempfile.TemporaryDirectory(dir=here) as d:
            src=here / d / 'frame'
            src.write_bytes(raw)
            dest=src.with_name('board.png')
            subprocess.run(['/usr/bin/sips','-c','540','498','--cropOffset','285','0',
                            '-s','format','png',src,'--out',dest],check=True,
                            stdout=subprocess.DEVNULL,timeout=4)
            dest.replace(here/'last-jump-board.png')
            print('已保存跳前棋盘',here/'last-jump-board.png')
    except (OSError,subprocess.SubprocessError) as e:
        print('棋盘保存失败',e)

def observe(m):
    raw = base64.b64decode(m.tool('screenshot', max_side=1080, fresh=True))
    p = json.loads(subprocess.check_output([detector,'game'], input=raw, timeout=3))
    if p=='finished':
        raise GameOver('已识别结算页')
    require(p, '未识别到棋子与平台，停止')
    state,score=p
    require(score>=0,'无法确认分数')
    m.jump_frame=raw
    return state,score

def stable(m):
    for attempt in range(3):
        try:
            return pair(m)
        except RuntimeError as e:
            if str(e) not in ('未识别到棋子与平台，停止','无法确认分数','画面不稳定') or attempt==2:
                raise
            time.sleep(.3)

def pair(m):
    a,first = observe(m)
    time.sleep(.25)
    b,score = observe(m)
    require(first==score and max(abs(x-y) for x,y in zip(a,b)) <= 4, '画面不稳定')
    return b,score

def landing(m, before, score):
    # Read only. Never repeat a press while its outcome is unknown.
    candidate=None
    repeats=0
    for k in range(6):
        if k: time.sleep(.35)
        try:
            board,points=pair(m)
        except RuntimeError as e:
            if str(e) not in ('未识别到棋子与平台，停止','无法确认分数','画面不稳定'):
                raise
            print('落地复查',k+1,str(e).replace('，停止',''))
            candidate=None
            repeats=0
            continue
        shift=max(abs(x-y) for x,y in zip(before[:4],board[:4]))
        if points>score:
            return board,points
        print('落地复查',k+1,'前',score,before,'后',points,board,'最大坐标变化',shift)
        if candidate and candidate[1]==points and max(abs(x-y) for x,y in zip(candidate[0],board))<=4:
            repeats+=1
        else:
            candidate=(board,points)
            repeats=1
        # Small scoreboard corrections can occur. Require both a new target
        # and a shifted player across three independent stable observations.
        if (repeats>=3 and 0<points<=score and score-points<=30
                and abs(board[0]-before[0])>=10 and abs(board[2]-before[2])>=12):
            print('连续三组确认棋子和平台已变化，沿用当前读分',points)
            return board,points
    raise RuntimeError('连续复查未确认落地，未重复按压')

def play(m,count):
    m.tool('status')
    info=m.tool('screen_info')
    print({k:info.get(k) for k in ('route','closed_loop','calibrated','screen_pt','link','error','link_error')})
    require(info['route']=='usb' and info['closed_loop'] and info['calibrated']
            and info['screen_pt']==[430,932], '检查 USB、校准及闭环')
    for check in itertools.count():
        try:
            state,score=stable(m)
            break
        except RuntimeError as e:
            if not any(t in str(e).lower() for t in ('mirror disconnected','no frame','未识别到棋子','无法确认分数','画面不稳定','mirror stalled')):
                raise
            if check%10==0: print('等待跳一跳棋盘，暂不按压',e)
            time.sleep(1)
    print('起始分数',score,'棋子、平台、毫秒',state)
    for i in (itertools.count() if count is None else range(count)):
        for attempt in range(3):
            m.jump_before=getattr(m,'jump_frame',None)
            m.tool('foreground_capture',name='jumpboard',from_last_screenshot=True)
            try:
                result=m.tool('long_press',x=255,y=240,ms=state[4],expect='jumpboard')
                break
            except RuntimeError as e:
                if 'not clicking' not in str(e) or attempt==2:
                    raise
                state2,score2=stable(m)
                require(score2==score and abs(state2[4]-state[4])<=5,'棋盘变化，停止')
                state=state2
        print('第',i+1,'跳',state[4],'ms，光标误差',result.get('error_pt'))
        time.sleep(1.35)
        try:
            after,new=landing(m,state,score)
        except GameOver:
            print('本局结束，最后确认分数',score,'跳前棋盘',state,'未点击结算页')
            save_board(m)
            return
        except RuntimeError:
            save_board(m)
            raise
        state,score=after,new
        print('得分',score,'新棋盘',state)

if __name__=='__main__':
    try:
        n=None if sys.argv[1:]==['--continuous'] else int(sys.argv[1])
        require(n is None or n>=0,'跳数不能为负数')
        with ExitStack() as stack:
            lock=stack.enter_context((here/'run.lock').open('a'))
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            wait_mirror(stack)
            profile=fixed_config(stack)
            print('固定按压点 (255,240)，仅在定位存疑时探测')
            m=Client(stack,binary,'--config-dir',profile,'--tcp',os.getenv("JUMP_ADDR","iphone-mcp.local:7777"),'--token-file',conf/'token','mcp')
            m.start()
            play(m,n)
    except KeyboardInterrupt:
        print('已手动停止')
    except Exception as e:
        print('已停止',e)
        sys.exit(1)
