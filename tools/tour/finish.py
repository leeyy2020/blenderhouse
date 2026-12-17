"""Grade, title and encode the locally rendered camera moves. No original footage is composited."""
from pathlib import Path
import os,sys,shutil,json,subprocess,math
import numpy as np
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
W=Path('work/tour')
O=Path('renders/ground-tour')
M=W/'master'; cache=W/'edit';cache.mkdir(exist_ok=True,parents=True)
ff=shutil.which('ffmpeg') or os.environ.get('FFMPEG')
if not ff:raise RuntimeError('Please add ffmpeg to PATH or set FFMPEG.')
shots=json.loads((O/'shots.json').read_text())
# Matching log. Input values are display referred AgX renders. Per-shot white balance is fixed across each move.
levels=[0,18,48,86,128,156,180,201,220,239,255]
grade=[
 ([3,20,50,88,130,156,179,196,221,247,254],1.11,(2,-1,-3)),
 ([2,16,44,86,129,156,178,204,228,246,253],1.09,(2.7,0,-3.8)),
 ([3,15,37,71,111,137,163,186,214,241,254],.97,(1,.3,1.7)),
 ([2,15,42,76,112,138,162,193,222,247,254],1.18,(13,-3,-12)),
 ([1,14,44,77,111,134,159,186,214,244,255],1.14,(2,0,-1)),
 ([2,17,48,78,108,132,155,185,213,240,255],1.16,(2,0,-1)),
 ([2,17,48,78,108,132,155,185,213,240,255],1.16,(2,0,-1)),
 ([2,17,42,70,103,129,152,179,206,239,255],1.17,(0,2,-3)),
 ([2,18,46,78,106,130,155,181,208,242,255],1.15,(1,0,-2)),
 ([3,16,42,78,119,145,170,193,221,242,255],1.09,(8,.6,-5))
]
def lut(i,lower=False):
    cube=cache/(('look%02d-lower.cube' if lower else 'look%02d.cube')%i)
    n=33
    values,sat,tint=grade[i]
    grid=np.linspace(0,255,n)
    b,g,r=np.meshgrid(grid,grid,grid,indexing='ij')
    pixels=np.stack([r,g,b],axis=-1).reshape(-1,3)
    y=pixels@np.array([.2126,.7152,.0722])
    base=np.interp(y,levels,values)
    k=(np.sin(np.pi*np.clip(y/255,0,1))**.725)[:,None]
    chroma=pixels-y[:,None]
    sat=sat-(sat-1)*.63*np.clip((np.ptp(pixels,axis=1)-66)/99.,0,1)
    target=base[:,None]+sat[:,None]*chroma+np.array(tint)[None,:]*k
    # Match warm practicals and cooler bounced daylight separately. The selection
    # depends only on scene colours, never on adjacent frames or auto exposure.
    cr,cg,cb=pixels.T
    span=np.ptp(pixels,axis=1)
    wood=(np.clip((cr-cb-24)/53,0,1)*np.clip((cr-cg)/20,0,1))[:,None]
    neutral=(1-np.clip((span-4)/36,0,1))[:,None]
    def tint_rgb(rr,gg,bb):
        return np.array([[rr,gg,bb]])*k
    if i==0:
        target+=tint_rgb(5,1,5)
    if i==1:
        target+=tint_rgb(13,6,8)+neutral*tint_rgb(3,2,2)
    if i==2:
        target+=tint_rgb(-3,1,8)+wood*tint_rgb(6,6,-23)+neutral*tint_rgb(-7,0,2)
    if i==3:
        if lower:
            target+=tint_rgb(4,23,42)+neutral*tint_rgb(7,14,17)+wood*tint_rgb(0,-9,-42)
        else:
            target+=tint_rgb(8,-1,-4)+(1-neutral)*tint_rgb(7,-5,-17)
        target+=wood*tint_rgb(1,9,-13)
    if i in (4,5,6,7,8):
        leaves=(np.clip((cg-cb)/35,0,1)*np.clip((cg-cr)/27,0,1))[:,None]
        target+=leaves*tint_rgb(23,21,2)
        if i==4:target+=tint_rgb(1,4,10)
        if i in (5,6,8):
            sunlit=np.clip((y-116)/74,0,1)[:,None]
            target+=tint_rgb(6,5,3)-wood*sunlit*tint_rgb(23,20,27)
        if i==7:target+=tint_rgb(9,10,11)
    # Maintain leaf separation and avoid chalky white objects. Gently compress saturated highlights.
    target=np.where(target>238,238+17*(1-np.exp(-np.maximum(target-238,0)/18)),target)
    with cube.open('w') as f:
        f.write('LUT_3D_SIZE '+str(n)+'\n')
        np.savetxt(f,np.clip(target/255.,0,1),fmt='%.6f')
    return cube
def labels(i):
    # Label, font, size, Y, visible from/to relative to start of shot.
    cards={0:[('Room Tour','Times New Roman Bold.ttf',77,315,.02,2.29),('一层 · 从餐桌到后院','Songti.ttc',43,410,.12,2.33)],
           1:[('玄关旁的健身区','Songti.ttc',51,312,.08,2.14)],
           2:[('餐厨一体','Songti.ttc',54,307,.21,2.5)],
           6:[('30 平后院','Songti.ttc',60,342,.19,2.98)],
           9:[('玻璃地板上的阅读角','Songti.ttc',48,300,.20,3.04)]}
    return cards.get(i,[])
def titlefilter(i,preview=False):
    filters=[]
    for text,font,size,y,a,b in labels(i):
        font='/System/Library/Fonts/Supplemental/'+font
        env='1' if preview else f'min(max((t-{a})/0.225,0),1)*min(max(({b}-t)/0.25,0),1)'
        filters.append(f"drawtext=fontfile='{font}':text='{text}':fontcolor=white:fontsize={size}:x=(w-tw)/2:y={y}:shadowcolor=black@0.46:shadowx=2:shadowy=3:borderw=1:bordercolor=black@0.13:alpha='{env}'")
    return ','.join(filters)
def gradefilter(i,check=False):
    pre='scale=1080:1920:flags=lanczos,setsar=1,' if check else ''
    den='' if check else 'atadenoise=0a=.014:0b=.026:1a=.015:1b=.034:2a=.015:2b=.034:s=5,'
    gradegraph=f'lut3d=file={lut(i)}:interp=tetrahedral'
    if i==3:
        # Smooth spatial transition from pendant-lit cupboards to the island
        # lit from the garden. The ramp follows the height of the counter.
        gradegraph=(f'split=2[lit][shade];[lit]{gradegraph}[lit_out];'
                    f'[shade]lut3d=file={lut(i,True)}:interp=tetrahedral[shade_out];'
                    'gradients=s=108x192:r=30:c0=black:c1=white:x0=60:y0=83:x1=55:y1=126:speed=0,'
                    'format=gbrp16le,scale=1080:1920:flags=bilinear[ramp];'
                    '[lit_out][shade_out][ramp]maskedmerge')
    return pre+'format=gbrp16le,'+gradegraph+',scale=iw:ih:flags=accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv444p,'+den+'unsharp=5:5:0.35:3:3:0.04,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
def run(args):
    subprocess.run([ff,'-nostdin','-hide_banner','-loglevel','error','-y','-filter_threads','5','-filter_complex_threads','6',*map(str,args)],check=True)
def sample():
    for i in range(len(shots)):
        d='v4' if i in [4,6,9] else 'v3'
        f=W/d/f'{i:02}_050.jpg'
        mid=(shots[i]['first']+shots[i]['last'])//2
        if (M/f'{mid:04}.png').exists():f=M/f'{mid:04}.png'
        filt=gradefilter(i,True)
        if labels(i):filt+=','+titlefilter(i,True)
        run(['-i',f,'-vf',filt+',scale=450:800','-frames:v',1,'-q:v',1,cache/f'look{i:02}.jpg'])
def segment(i):
    row=shots[i];start=row['first'];end=row['last'];count=end-start+1
    assert all((M/f'{n:04}.png').is_file() for n in range(start,end+1))
    filt=f'trim=end_frame={count},'+gradefilter(i)
    if i==9:filt+=',fade=out:st=3.02:d=0.38'
    encoder=['-frames:v',count,'-an','-c:v','libx264','-threads','4','-preset','medium','-crf','14',
          '-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-video_track_timescale','90000']
    ti=titlefilter(i)
    src=['-framerate','30','-start_number',start,'-i',M/'%04d.png']
    c=cache/f'clean-{i:02}.mp4';g=cache/f'type-{i:02}.mp4'
    if ti:
        run([*src,'-filter_complex','[0:v]'+filt+'[base];[base]split=2[u][c];[u]format=yuv420p[clean];[c]'+ti+',format=yuv420p[type]',
              '-map','[clean]',*encoder,c,'-map','[type]',*encoder,g])
    else:
        run([*src,'-vf',filt,*encoder,c])
        if g.exists():g.unlink()
        os.link(c,g)
    print('ENCODED',i,start,end,flush=True)
def mux(variant,name,total=10):
    mix=variant=='type'
    listing=cache/(variant+'.ffconcat')
    listing.write_text('ffconcat version 1.0\n'+''.join(f"file '{variant}-{j:02}.mp4'\n" for j in range(total)))
    end=shots[total-1]['last']/30
    track=W/('mix.wav' if mix else 'ambience.wav')
    fx='volume=2.2dB' if mix else 'volume=15dB'
    if total<len(shots):fx+=f',afade=t=out:st={end-.62:.6f}:d=0.575'
    run(['-f','concat','-safe','0','-i',listing,'-i',track,'-map','0:v:0','-map','1:a:0',
         '-c:v','copy','-video_track_timescale','90000','-af',fx,'-c:a','aac',
         '-b:a','224k','-ar','48000','-t',f'{end:.8f}','-metadata','title=A 宅 · 一层 Room Tour',
         '-metadata','comment=Blender architectural reconstruction · generated camera sequence',
         '-movflags','+faststart',name])
def materials():
    """Keep the local viewing copy self-contained. References are separate from the edit."""
    frames=json.loads(Path('catalog/data.js').read_text().split('=',1)[1].strip().rstrip(';'))['frames']
    rows=[]
    folder=O/'原片对照'
    folder.mkdir(exist_ok=True)
    for row,sec in zip(shots,[1,4,136,8,12,14,16,20,24,140],strict=True):
        source=Path(frames[str(sec)]['file'])
        ref=folder/(f'{sec:03}'+source.suffix)
        shutil.copyfile(source,ref)
        rows.append(dict(**row,sec=sec,ref=ref.relative_to(O).as_posix()))
    (O/'timeline.js').write_text('window.shots = '+json.dumps(rows,ensure_ascii=False,indent=2)+';\n')
    (O/'音频').mkdir(exist_ok=True)
    for name,label in [('instrumental','配乐'),('ambience','环境声'),('mix','混音')]:
        shutil.copyfile(W/(name+'.wav'),O/'音频'/(label+'.wav'))
    for shot,n,name in [(0,52,'入户.jpg'),(2,192,'封面.jpg')]:
        t=(n-shots[shot]['first']-1)/30
        run(['-ss',str(t),'-i',cache/f'clean-{shot:02}.mp4','-frames:v',1,'-q:v',1,O/name])
if __name__=='__main__':
    opt=sys.argv[1:]
    if 'sample' in opt:sample()
    if 'all' in opt or 'ready' in opt:
        for i,row in enumerate(shots):
            if 'ready' in opt and not (M/f"{row['last']:04}.png").is_file():break
            if 'redo' in opt or not (cache/f'type-{i:02}.mp4').exists():segment(i)
    if 'mux' in opt:
        mux('type',O/'一层-RoomTour.mp4')
        mux('clean',O/'一层-无字幕环境声.mp4')
    if 'materials' in opt:materials()

