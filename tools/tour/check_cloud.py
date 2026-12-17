"""Verify the benchmark package. Do not mix any downloaded frames into the master."""
from pathlib import Path
import hashlib,json,zipfile,statistics,sys
import cv2 as cv
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work/walk'
O=ROOT/'renders/ground-walk'
api='OPTIX' if len(sys.argv)<2 else sys.argv[1]
assert api in ('CUDA','OPTIX','GPU-DENOISE')
dst=W/'cloud'/api
dst.mkdir(exist_ok=True,parents=True)
frames=list(range(559,562 if api=='GPU-DENOISE' else 565))
with zipfile.ZipFile(W/'cloud'/(api+'-trial.zip')) as z:
    assert all(i.file_size<32*1024*1024 for i in z.infolist())
    info=json.loads(z.read('result.json'))
    assert info['backend']==('OPTIX' if api=='GPU-DENOISE' else api)
    assert hashlib.sha256((O/'一层连续漫游.blend').read_bytes()).hexdigest()==info['scene_sha256']
    for j in frames:
        p=dst/f'{j:04}.png'
        raw=z.read(p.name)
        assert hashlib.sha256(raw).hexdigest()==info['sha256'][p.name]
        p.write_bytes(raw)
    (dst/'result.json').write_bytes(z.read('result.json'))
    (dst/'blender.log').write_bytes(z.read('blender.log'))
    if 'gpu.csv' in z.namelist():(dst/'gpu.csv').write_bytes(z.read('gpu.csv'))
def warm(a,b):
    times=[(W/f'table/{k:04}.png').stat().st_mtime for k in range(a,b+1)]
    return round(statistics.median(y-x for x,y in zip(times,times[1:])),3)
info['local_same_frames_s']=warm(frames[0],frames[-1])
info['denoiser_target']='GPU' if api=='GPU-DENOISE' else 'CPU'
info['local_table_sequence_s']=warm(537,602)
info['delta']=[]
for j in frames:
    left=cv.imread(str(W/f'table/{j:04}.png'))
    right=cv.imread(str(dst/f'{j:04}.png'))
    assert left.shape==right.shape==(1920,1080,3)
    d=cv.absdiff(left,right)
    info['delta'].append(dict(frame=j,mae=round(float(np.mean(d)),4),p95=int(np.percentile(d,95)),psnr=round(float(cv.PSNR(left,right)),3)))
    if j==560:
        cv.imwrite(str(dst/'compare.jpg'),cv.resize(np.hstack([left,right]),(756,672),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,94])
        cv.imwrite(str(O/f'Colab-{api}-0560.png'),right,[cv.IMWRITE_PNG_COMPRESSION,4])
(O/f'Colab-{api}-检查.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print(info['hardware'],info.get('warm_s'),info['local_same_frames_s'],info['local_table_sequence_s'],info['delta'])

