"""Write a small offline progress snapshot without ever changing raw frames."""
from pathlib import Path
from datetime import datetime
import time,os,sys,json,subprocess
import cv2 as cv, numpy as np
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT)
W=ROOT/'work/walk'
O=ROOT/'renders/ground-walk'
cv.setNumThreads(2)
def snapshot(folder):
    found={}
    with os.scandir(folder) as fs:
        for f in fs:
            if len(f.name)==8 and f.name.endswith('.png') and f.name[:4].isdigit():
                info=f.stat()
                if info.st_size>10000:found[int(f.name[:4])]=info.st_mtime
    return found
def highest(d):
    return next((f-1 for f in range(1,1081) if f not in d),1080)
start=time.time();last=-1;last_change=start
while True:
    master=snapshot(W/'master');stable=snapshot(W/'stable');graded=snapshot(W/'graded')
    recent=sorted(t for n,t in master.items() if not 537<=n<=602)
    spf=0
    if len(recent)>=12:
        spf=float(np.median(np.diff(recent[-62:])))
    current=highest(graded)
    if current!=last:
        last_change=time.time()
        frame=W/f'graded/{current:04}.png'
        if current and frame.is_file():
            a=cv.imread(str(frame))
            if a is not None:
                cv.imwrite(str(W/'monitor.tmp.jpg'),cv.resize(a,(450,800),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,93])
                (W/'monitor.tmp.jpg').replace(W/'monitor.jpg')
        last=current
    done=all((O/file).exists() for file in ['一层-RoomTour.mp4','一层-无字幕环境声.mp4'])
    info=dict(total=1080,master=len(master),stable=len(stable),graded=current,
              rendered=highest(master),updated=datetime.now().strftime('%H:%M:%S'),
              spf=round(spf,2),minutes=round((1080-len(master))*spf/60),done=done)
    (W/'progress.tmp').write_text('window.state = '+json.dumps(info)+';\n')
    (W/'progress.tmp').replace(W/'progress.js')
    if done or time.time()-last_change>1200 or '--once' in sys.argv:break
    time.sleep(8)

