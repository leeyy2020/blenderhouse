"""Validate the downloaded local deliverables and verify frame-level alignment against the source sequence."""
from pathlib import Path
import sys,subprocess,shutil,json,statistics,hashlib,re
import cv2 as cv
import numpy as np
import temporal
cv.setNumThreads(5)
ROOT=Path(__file__).resolve().parents[2]
from walk_paths import W,OUT as O,REV
N=1080
def run(cmd):
    return subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def check_motion(a,b):
    # Full resolution crops follow the same 1/30 s cadence. Use a single
    # correspondence field for both versions so changing the estimator cannot
    # account for the difference. Downsample only for the flow calculation.
    old=None
    flow=temporal.flow_estimator()
    xy=temporal.grid(640,360)
    e=[]
    for j in range(a,b+1):
        imgs=[]
        for d in ('master','stable'):
            file=W/f'{d}/{j:04}.png'
            im=cv.imread(str(file),cv.IMREAD_GRAYSCALE)
            assert im is not None and im.shape==(1920,1080),file
            imgs.append(cv.resize(im,(360,640),interpolation=cv.INTER_AREA))
        if old is not None:
            disp=flow.calc(cv.GaussianBlur(imgs[0],(3,3),.64),cv.GaussianBlur(old[0],(3,3),.64),None)
            e.append([float(cv.absdiff(v,temporal.remap(o,xy+disp))[22:-22,22:-22].mean()) for v,o in zip(imgs,old)])
        old=imgs
    return dict(first=a,last=b,raw=round(float(np.mean(e,axis=0)[0]),4),filtered=round(float(np.mean(e,axis=0)[1]),4))
def check_video(file):
    attrs=json.loads(run(['ffprobe','-loglevel','error','-show_streams','-show_format','-of','json',file]).stdout)
    v,a=attrs['streams']
    assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['pix_fmt'],v['color_transfer'],v['color_space'],v['color_primaries'])==('h264',1080,1920,'30/1','yuv420p','bt709','bt709','bt709')
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
    assert all(abs(float(s['duration'])-36)<.0001 and abs(float(s['start_time']))<.0001 for s in [a,v])
    assert int(v['nb_frames'])==N
    times=run(['ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pts','-of','csv=p=0',file]).stdout.splitlines()
    assert sorted(int(t) for t in times)==list(range(0,N*3000,3000))
    log=run(['ffmpeg','-xerror','-nostdin','-nostats','-hide_banner','-i',file,'-af','ebur128=peak=true','-f','null','-']).stderr.split('Summary:')[-1]
    lufs=float(re.search(r'I:\s*([-.0-9]+) LUFS',log)[1])
    peak=float(re.search(r'Peak:\s*([-.0-9]+) dBFS',log)[1])
    assert peak<-.5
    cap=cv.VideoCapture(str(file))
    delta=[];levels=[];checks=[]
    prev=None
    for i in range(1,N+1):
        ok,img=cap.read()
        assert ok and img.shape==(1920,1080,3)
        im=cv.resize(cv.cvtColor(img,cv.COLOR_BGR2GRAY),(162,288),interpolation=cv.INTER_AREA)
        levels.append(float(im.mean()))
        if prev is not None:delta.append(float(cv.absdiff(im,prev).mean()))
        if i%30==1 or i in (536,537,602,603,1080):
            ref=cv.imread(str(W/f'graded/{i:04}.png'),cv.IMREAD_GRAYSCALE)
            ref=cv.resize(ref,(162,288),interpolation=cv.INTER_AREA)
            checks.append(float(cv.absdiff(im[85:],ref[85:]).mean()))
        prev=im
    assert not cap.read()[0]
    cap.release()
    assert min(levels)>20 and max(levels)<248 and max(checks)<4
    info=dict(name=file.name,bytes=file.stat().st_size,sha256=sha(file),codec='H.264 · yuv420p · Rec.709',resolution=[1080,1920],fps=30,decoded=N,seconds=36,audio='AAC stereo 48000 Hz',lufs=lufs,true_peak_dBTP=peak,duplicate_pairs=sum(d==0 for d in delta),luma_range=[round(min(levels),2),round(max(levels),2)],max_delta=round(max(delta),2),peak_delta_frame=int(np.argmax(delta))+2,alignment_mae_max=round(max(checks),3))
    print(info,flush=True)
    return info
def verify():
    for d in ('master','stable','graded'):
        bad=[j for j in range(1,N+1) if not temporal.ready_png(W/f'{d}/{j:04}.png')]
        assert not bad,(d,bad)
    if REV=='v1':
        for n in range(537,603):
            assert sha(W/f'master/{n:04}.png')==sha(W/f'table/{n:04}.png')
    records=[check_video(O/p) for p in ('一层-RoomTour.mp4','一层-无字幕环境声.mp4')]
    consistency=[check_motion(a,b) for a,b in [(37,48),(181,192),(225,238),(419,430),(538,549),(562,573),(685,696),(839,850),(943,954),(1034,1045)]]
    check=dict(project='一层连续漫游.blend',engine='Cycles Metal',samples=32,computer='local',reused_frames=[537,602] if REV=='v1' else [],videos=records,temporal_luma_mae_360x640=consistency)
    (O/'成片检查.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n')
    print('Video checks complete')
if __name__=='__main__':
    if len(sys.argv)>1:print(check_motion(int(sys.argv[1]),int(sys.argv[2])))
    else:verify()

