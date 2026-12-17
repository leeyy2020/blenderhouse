"""Collapse four physically sampled camera times into each 1/60 s viewport frame."""
from pathlib import Path
import os,sys,subprocess,json,shutil
ROOT=Path(__file__).resolve().parents[2]
os.chdir(ROOT)
from walk_paths import W,OUT as O,REV
source=W/'smooth'
out=O/'一层-连续运镜-60帧.mp4'
ff=shutil.which('ffmpeg') or os.getenv('FFMPEG')
def encode(first,last,dest):
    assert (last-first+1)%4==0
    absent=[i for i in range(first,last+1) if not (source/f'{i:05}.jpg').exists()]
    if absent:raise ValueError(f'Missing {len(absent)} viewport samples incl {absent[0]}')
    # The scene clock, projection and door are supersampled together. No motion interpolation.
    vf=("tmix=frames=4:weights='1 3 3 1',select='eq(mod(n,4),3)',setpts=N/(60*TB),"
        "gblur=sigma=0.48:steps=2,scale=720:1280:flags=area+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,"
        "format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,setsar=1")
    n=(last-first+1)//4
    subprocess.run([ff,'-v','error','-nostdin','-y','-filter_threads','8','-framerate','240','-start_number',str(first),
                    '-threads','5','-i',str(source/'%05d.jpg'),'-an','-vf',vf,'-frames:v',str(n),'-r','60','-c:v','libx264',
                    '-threads','8','-preset','fast','-crf','14','-g','60','-movflags','+faststart',
                    '-metadata','title=A 宅 · 从玄关到后院 · 连续步行预演',str(dest)],check=True)
if __name__=='__main__':
    if len(sys.argv)>1:
        f,l=map(int,sys.argv[1:3])
        encode(f*8-1,l*8+6,W/f'test{f}.mp4')
    else:
        encode(7,8646,W/'smooth.mp4')
        (W/'smooth.mp4').replace(out)
        if REV=='v2':
            for t,label in [(0,'入户'),(11.3,'楼梯与电梯-灰模'),(14.67,'健身房-灰模'),(18,'餐桌-灰模')]:
                subprocess.run([ff,'-loglevel','error','-nostdin','-y','-ss',str(t),'-i',out,
                                '-frames:v','1','-q:v','1',O/(label+'.jpg')],check=True)

