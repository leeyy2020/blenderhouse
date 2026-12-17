"""Motion-compensated, edge-protected temporal cleanup for Cycles camera renders.

All output frames have their own 3D sample at the correct camera pose. Neighbours
only contribute where patch colour, forward and reverse correspondence agree.
"""
import sys,json,functools,time
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(5)
ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work/walk'
O=ROOT/'renders/ground-walk'

def gray(a):
    return cv.cvtColor(a,cv.COLOR_BGR2GRAY)
def remap(a,uv,mode=cv.INTER_LINEAR):
    return cv.remap(a,uv,None,mode,borderMode=cv.BORDER_REPLICATE)
def grid(h,w):
    yy,xx=np.mgrid[:h,:w].astype(np.float32)
    return np.dstack((xx,yy))
def flow_estimator():
    p=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    p.setFinestScale(1)
    p.setVariationalRefinementIterations(5)
    return p
def error_map(a,b,xy,flow):
    d=flow.calc(a,b,None)
    return cv.absdiff(a,remap(b,xy+d))
def ready_png(path):
    if not path.is_file() or path.stat().st_size<10000:
        return False
    with path.open('rb') as stream:
        stream.seek(-12,2)
        return stream.read()==b'\x00\x00\x00\x00IEND\xaeB`\x82'

def filter_frames(source,dest,first,last,live=False,resume=False):
    dest.mkdir(exist_ok=True,parents=True)
    @functools.lru_cache(8)
    def read(f):
        p=source/f'{f:04}.png'
        if live:
            limit=time.monotonic()+600
            while not ready_png(p):
                if time.monotonic()>limit:raise TimeoutError(p)
                time.sleep(.5)
        a=cv.imread(str(p))
        if a is None:raise FileNotFoundError(f)
        return a,cv.GaussianBlur(gray(a),(5,5),.79)
    h,w=read(first)[0].shape[:2]
    xy=grid(h,w)
    flow=flow_estimator()
    # Cache displacements in each direction, retaining adjacent frames only.
    @functools.lru_cache(14)
    def step(i,j):
        return flow.calc(read(i)[1],read(j)[1],None)
    for i in range(first,last+1):
        fname=dest/f'{i:04}.png'
        if resume and ready_png(fname):continue
        rgb=read(i)[0].astype(np.float32)
        acc=rgb.copy()
        norm=np.ones((h,w),np.float32)
        low=cv.erode(rgb,None)-6; high=cv.dilate(rgb,None)+6
        for direction in (-1,1):
            uv=xy.copy()
            valid=np.ones_like(norm)
            for k,scale in [(1,.96),(2,.73),(3,.47)]:
                j=i+direction*k
                if not first<=j<=last:break
                a=step(j-direction,j)
                disp=a if k==1 else remap(a,uv)
                uv+=disp
                reverse=remap(step(j,j-direction),uv)
                fb=disp+reverse
                dist=fb[:,:,0]**2+fb[:,:,1]**2
                valid*=np.maximum(0.,1.-dist/1.7)
                valid[(uv[:,:,0]<0)|(uv[:,:,1]<0)|(uv[:,:,0]>w-1)|(uv[:,:,1]>h-1)]=0
                other=remap(read(j)[0],uv,cv.INTER_CUBIC).astype(np.float32)
                delta=np.abs(other-rgb)
                diff=.30*delta[:,:,0]+.42*delta[:,:,1]+.28*delta[:,:,2]
                patch=cv.GaussianBlur(diff,(5,5),1.)
                confidence=scale*valid/(1.+(diff/26)**4+(patch/17)**4)
                acc+=np.minimum(high,np.maximum(low,other))*confidence[:,:,None]
                norm+=confidence
        filtered=np.uint8(np.clip(np.rint(acc/norm[:,:,None]),0,255))
        temp=fname.with_suffix('.writing.png')
        if not cv.imwrite(str(temp),filtered,[cv.IMWRITE_PNG_COMPRESSION,1]):raise IOError(fname)
        temp.replace(fname)
        if i==last or i%25==0:print('CLEAN',i,flush=True)

def quantify():
    flow=flow_estimator()
    # Same 37-frame window and same moving flower ROI for all treatments.
    # Fit displacements to the new unfiltered 32-sample render, then apply
    # exactly the same vector to all three versions.
    stats=[[] for _ in range(3)]
    xy=None; previous=None
    for n in range(170,207):
        old=cv.imread(str(ROOT/f'work/tour/master/{n:04}.png'))[696:1486,300:972]
        orig=cv.imread(str(W/f'petals/{n:04}.png'))
        clean=cv.imread(str(W/f'petals-stable/{n:04}.png'))
        curr=list(map(gray,[old,orig,clean]))
        if previous is not None:
            if xy is None:xy=grid(*orig.shape[:2])
            d=flow.calc(curr[1],previous[1],None)
            mid=round(415-3.55*(n-188))
            roi=(slice(163,383),slice(mid-135,mid+135))
            for m in range(3):
                residual=cv.absdiff(curr[m],remap(previous[m],xy+d))
                stats[m].append(float(residual[roi].mean()))
        previous=curr
    report={'frames':[170,206],'pairs':36,'measure':'mean absolute 8-bit luma residual in tracked bouquet after identical motion alignment',
            'original_16':np.mean(stats[0]),'revised_32':np.mean(stats[1]),'revised_32_and_temporal':np.mean(stats[2])}
    print(report,flush=True)
    (O/'flower-check.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='petals':
        filter_frames(W/'petals',W/'petals-stable',163,215)
        quantify()
    elif sys.argv[1]=='stats':quantify()
    else:filter_frames(W/sys.argv[1],W/sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),'--live' in sys.argv,'--resume' in sys.argv)

