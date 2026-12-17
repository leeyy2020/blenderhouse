"""Local, read-only observer for the v2 Cycles run. Does not depend on the Blender process."""
from pathlib import Path
from datetime import datetime,timedelta
from statistics import median
import time,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work/walk-v2'
OUT=ROOT/'renders/ground-walk-v2'
spec=json.loads((OUT/'path-check.json').read_text())
N=spec['frames'];fps=spec['fps']
ff=os.environ.get('FFMPEG') or shutil.which('ffmpeg')
def publish(path,content):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(content)
    tmp.replace(path)
def ready(path):
    try:
        with path.open('rb') as f:
            f.seek(-12,2)
            return f.read()==b'\x00\x00\x00\x00IEND\xaeB`\x82'
    except OSError:return False
def update(dir,n):
    if n and not (dir/f'{n:04}.png').is_file():n=0
    while n<N and ready(dir/f'{n+1:04}.png'):n+=1
    return n
def preview(n):
    if not n:return
    path=W/'graded'/f'{n:04}.png'
    cmd=[ff,'-v','error','-nostdin','-threads','1','-i',str(path),'-vf','scale=540:960:flags=area','-frames:v','1','-threads','1','-q:v','2','-c:v','mjpeg','-f','image2pipe','pipe:1']
    publish(W/'latest.jpg',subprocess.check_output(cmd,timeout=10))
def status(state):
    now=datetime.now()
    for name in ['master','stable','graded']:state[name]=update(W/name,state.get(name,0))
    n=state['master']
    if state['graded']!=state.get('preview',0):
        try:preview(state['graded']);state['preview']=state['graded']
        except (OSError,subprocess.SubprocessError) as exc:print(exc,flush=True)
    stamps=[(W/'master'/f'{f:04}.png').stat().st_mtime for f in range(max(1,n-60),n+1)]
    spf=median(b-a for a,b in zip(stamps,stamps[1:])) if len(stamps)>2 else 0
    seconds=max(0,round((N-n)*spf))
    versions=['一层-RoomTour.mp4','一层-无字幕环境声.mp4']
    movies=sum(int((OUT/name).is_file() and (not stamps or (OUT/name).stat().st_mtime>=stamps[-1])) for name in versions)
    checked=movies==2 and (OUT/'成片检查.json').is_file() and (OUT/'成片检查.json').stat().st_mtime>=max((OUT/name).stat().st_mtime for name in versions)
    encoded=any((W/f).is_file() for f in ('stage-music.mp4','stage-clean.mp4'))
    step='渲染中' if n<N else ('后期处理中' if state['graded']<N else '正在合成')
    if movies==2:step='成片已验证' if checked else '检查成片中'
    delayed=n<N and stamps and time.time()-stamps[-1]>max(70,spf*10)
    if delayed:step='等待新帧'
    state.update(total=N,fps=fps,updated=now.strftime('%H:%M:%S'),clock=int(now.timestamp()),
                 stage=step,spf=round(spf,2),seconds=seconds,eta=(now+timedelta(seconds=seconds)).strftime('%H:%M'),
                 movies=movies,encoding=encoded,done=checked)
    publish(W/'progress.js',('window.walkStatus='+json.dumps(state,ensure_ascii=False)+';\n').encode())
    return checked
if __name__=='__main__':
    publish(W/'进度.html',Path(__file__).with_name('layout_progress.html').read_bytes())
    state={}
    while True:
        if status(state) or '--once' in sys.argv:break
        time.sleep(2)
    print(state)
