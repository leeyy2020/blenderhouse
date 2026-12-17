"""Measure frame cadence and motion-compensated luma residual on identical 1/30 s intervals."""
from pathlib import Path
import json
import cv2 as cv
import numpy as np
from temporal import grid,remap,flow_estimator,O,W
cv.setNumThreads(6)
videos=[cv.VideoCapture(str(O/name)) for name in ('一层-连续运镜预演.mp4','一层-连续运镜-60帧.mp4')]
assert [int(v.get(cv.CAP_PROP_FRAME_COUNT)) for v in videos]==[1080,2160]
windows=[('阅读角',169,206),('装饰树',213,246),('楼梯',274,304),('健身区',399,441),
         ('餐桌与花',530,588),('岛台与厨房',680,721),('院门',869,917),('后院绿植',941,988)]
flow=flow_estimator()
xy=grid(960,540)
results=[]
for name,a,b in windows:
    for k,v in enumerate(videos):v.set(cv.CAP_PROP_POS_FRAMES,(a-1)*(k+1))
    old=None; pairs=[]
    for i in range(a,b+1):
        imgs=[]
        for k,v in enumerate(videos):
            ret,frame=v.read()
            assert ret
            im=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
            if k:
                im=cv.resize(im,(540,960),interpolation=cv.INTER_AREA)
                v.grab()
            imgs.append(im)
        if old is not None:
            diff=[]
            for k in range(2):
                u=cv.GaussianBlur(imgs[k],(5,5),.7);v=cv.GaussianBlur(old[k],(5,5),.7)
                field=flow.calc(u,v,None)
                aligned=remap(old[k],xy+field)
                diff.append(float(cv.absdiff(aligned,imgs[k])[40:-40,38:-38].mean()))
            pairs.append(diff)
        old=imgs
    first,second=[float(x) for x in np.mean(pairs,axis=0)]
    result=dict(name=name,first_frame=a,last_frame=b,pairs=b-a,old=round(first,3),new=round(second,3),reduction_pct=round(100*(1-second/first),1))
    results.append(result)
    print(result,flush=True)
for v in videos:v.release()
(O/'preview-check.json').write_text(json.dumps({'metric':'Mean absolute luma residual after motion alignment. Both at 540 x 960 with a 1/30 s time interval. Includes occlusions and camera motion.','regions':results},ensure_ascii=False,indent=2)+'\n')

