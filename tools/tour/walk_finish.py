"""Continuous finishing pass for the approved one-camera walk. All time codes are in seconds."""
from pathlib import Path
import functools,os,json,sys,shutil,time,subprocess
import cv2 as cv
import numpy as np
from numba import njit
from finish import ROOT,lut,run
from temporal import ready_png

from walk_paths import W,OUT as O,REV
src=W/'stable'; dest=W/'graded'
dest.mkdir(exist_ok=True,parents=True)
cv.setNumThreads(3)
N=1080;FPS=30
# Smooth tone and white balance by camera time only. No automatic per-frame corrections.
# First table values correspond to the approved full-size test.
keys=[(0.,0),(3.6,0),(5.95,9),(7.22,9),(10.6,1),(14.8,1),
      (17.88,2),(23.5,2),(26.1,4),(26.84,4),(29.45,6),(31.4,6),(34.95,7),(36.,7)]
@functools.lru_cache(None)
def look(i):
    rows=np.loadtxt(lut(i),skiprows=1,dtype=np.float32)
    return np.ascontiguousarray(rows.reshape(33,33,33,3)[:,:,:,::-1]*255.)
def grade_at(t):
    t=min(max(t,0.),36.)
    for (a,i),(b,j) in zip(keys,keys[1:]):
        if t<=b:
            if i==j:return look(i)
            u=(t-a)/(b-a)
            blend=u*u*u*(10+u*(6*u-15))
            return np.ascontiguousarray(look(i)*(1-blend)+look(j)*blend,dtype=np.float32)
    return look(keys[-1][1])
@njit(fastmath=True,nogil=True)
def apply_3d(im,cube):
    # Tetrahedral interpolation in display-referred BGR, same axis order as the .cube LUTs.
    out=np.empty_like(im)
    s=32./255
    for y in range(im.shape[0]):
        for x in range(im.shape[1]):
            b=im[y,x,0]*s;g=im[y,x,1]*s;r=im[y,x,2]*s
            k=min(int(b),31);j=min(int(g),31);i=min(int(r),31)
            fb=b-k;fg=g-j;fr=r-i
            base=(k*33+j)*33+i
            a=1089;d=33;e=1
            if fg>fb:fb,fg=fg,fb;a,d=d,a
            if fr>fg:fg,fr=fr,fg;d,e=e,d
            if fg>fb:fb,fg=fg,fb;a,d=d,a
            for c in range(3):
                value=(1-fb)*cube[base,c]+(fb-fg)*cube[base+a,c]+(fg-fr)*cube[base+a+d,c]+fr*cube[base+1123,c]
                out[y,x,c]=min(255,max(0,int(value+.5)))
    return out
def color(first=1,last=N,live=False,redo=False):
    for f in range(first,last+1):
        p=src/f'{f:04}.png';q=dest/p.name
        if not redo and ready_png(q) and p.is_file() and q.stat().st_mtime>=p.stat().st_mtime:continue
        timeout=time.monotonic()+900
        while live and not ready_png(p):
            if time.monotonic()>timeout:raise TimeoutError(p)
            time.sleep(.5)
        img=cv.imread(str(p))
        assert img is not None and img.shape==(1920,1080,3),p
        graded=apply_3d(img,grade_at((f-1)/FPS).reshape(-1,3))
        temp=q.with_suffix('.writing.png')
        assert cv.imwrite(str(temp),graded,[cv.IMWRITE_PNG_COMPRESSION,1])
        temp.replace(q)
        if f%30==0 or f==last:print('GRADE',f,flush=True)

def titles():
    lines=[
      ('Room Tour','Times New Roman Bold.ttf',83,309,.26,2.92),
      ('一层 · 从玄关到后院','Songti.ttc',44,412,.41,3.02),
      ('玻璃地板上的阅读角','Songti.ttc',48,303,5.28,7.48),
      ('玄关旁的健身区','Songti.ttc',50,307,12.95,15.5),
      ('餐厨一体','Songti.ttc',55,310,17.83,20.88),
      ('30 平后院','Songti.ttc',55,310,28.39,31.28)]
    if REV=='v2':
        lines[2]=(lines[2][0],lines[2][1],48,303,5.98,7.8)
        lines.insert(3,('楼梯与电梯','Songti.ttc',48,307,10.68,12.35))
        lines[4]=('健身房','Songti.ttc',50,307,13.62,15.56)
    filters=[]
    for text,font,size,y,start,end in lines:
        fp=Path('/System/Library/Fonts/Supplemental')/font
        assert fp.exists(),fp
        alpha=f'min(max((t-{start})/0.34,0),1)*min(max(({end}-t)/0.32,0),1)'
        filters.append(f"drawtext=fontfile='{fp}':text='{text}':fontcolor=white:fontsize={size}:x=(w-tw)/2:y={y}:shadowcolor=black@0.45:shadowx=2:shadowy=3:borderw=1:bordercolor=black@0.14:alpha='{alpha}'")
    return ','.join(filters)
def video(frames=N,final=True):
    assert all(ready_png(dest/f'{n:04}.png') for n in range(1,frames+1))
    assert frames<=N and (not final or frames==N)
    names=['一层-无字幕环境声.mp4','一层-RoomTour.mp4']
    targets=[W/'stage-clean.mp4',W/'stage-music.mp4'] if final else [W/f'clean-{frames}.mp4',W/f'preview-{frames}.mp4']
    dur=frames/FPS
    common=(f'[0:v]trim=end_frame={frames},setsar=1,scale=iw:ih:flags=accurate_rnd+full_chroma_int:'
            'out_color_matrix=bt709:out_range=tv,format=yuv444p,unsharp=5:5:0.18:3:3:0.02,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,split[c][m];'
            '[c]format=yuv420p[ori];[m]'+titles()+',format=yuv420p[music]')
    args=['-framerate',FPS,'-start_number','1','-threads','5','-i',dest/'%04d.png',
          '-i',W/'ambience.wav','-i',W/'mix.wav','-filter_complex',common]
    for j,(name,out) in enumerate(zip(names,targets)):
        adj='volume=16dB' if not j else 'volume=3dB'
        if not final:adj+=f',afade=t=out:st={max(0.,dur-.66)}:d=.6'.replace('d=.6','d=0.6')
        args+=['-map','[music]' if j else '[ori]','-map',f'{j+1}:a:0',
               '-c:v','libx264','-threads','6','-g','60','-preset','slow' if final else 'fast','-crf','14' if final else '16',
               '-pix_fmt','yuv420p','-video_track_timescale',90000,'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
               '-c:a','aac','-af',adj,'-b:a','256k','-ar','48000','-t',f'{dur:.8f}',
               '-metadata','title=A 宅 · 一层 Room Tour' if j else 'title=A 宅 · 一层漫游 · 环境声',
               '-metadata','comment=Blender Cycles | Continuous architectural visualization | A Residence',
               '-movflags','+faststart',out]
    run(args)
    if final:
        for name,out in zip(names,targets):out.replace(O/name)
    print('ENCODED',frames,'frames',dur,'seconds',flush=True)
def stills():
    out=O/'关键画面'
    out.mkdir(exist_ok=True)
    shots=[(42,'玄关'),(200,'阅读角'),(282,'餐厅与楼梯'),(376,'咖啡柜'),(428,'健身区'),
                   (552,'餐桌'),(685,'餐岛'),(862,'木平台'),(1018,'后院')]
    if REV=='v2':
        shots[1:5]=[(213,'阅读角'),(295,'餐厅'),(339,'楼梯与电梯'),(392,'咖啡柜'),(445,'健身房')]
        shots.insert(0,(1,'入户'))
    for n,name in shots:
        p=dest/f'{n:04}.png'
        run(['-i',p,'-frames:v',1,'-q:v',1,'-pix_fmt','yuvj444p',out/f'{n:04}-{name}.jpg'])
    if REV=='v2':
        run(['-i',W/'master/0541.png','-frames:v',1,'-q:v',1,'-pix_fmt','yuvj444p',O/'餐桌-写实测试.jpg'])
    audio=O/'音频';audio.mkdir(exist_ok=True)
    for eng,chs in [('instrumental','配乐'),('ambience','环境声'),('mix','混音')]:
        shutil.copyfile(W/(eng+'.wav'),audio/(chs+'.wav'))
if __name__=='__main__':
    args=sys.argv[1:]
    if args[0]=='grade':color(live='--live' in args,redo='--redo' in args)
    if args[0]=='preview':video(int(args[1]),False)
    if args[0]=='stills':stills()
    if args[0]=='encode':video()
    if args[0]=='all':
        color(live=True)
        stills()
        video()

