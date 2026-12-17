"""Regenerate AI draft geometry locally. Keep the source drafts outside the curated catalog."""
from pathlib import Path
import os, subprocess, sys, time, fcntl, json, math, hashlib
ROOT=Path(__file__).resolve().parents[2]
RUNTIME=ROOT.parent/'Pixal3D-test'/'runtime'
for key in sys.argv[1:]:
    ref=ROOT/'references'/key/'generated'/f'{key}-01.png'
    d=ROOT/'work'/'ground'/key
    d.mkdir(parents=True,exist_ok=True)
    out=d/'pixal.glb'
    if out.exists() and (d/'record.json').exists(): continue
    cmd=[str(RUNTIME/'bin/pixal3d-sv'),'--sv-image',str(ref),'--models',str(RUNTIME/'weights'),
         '--res','1024','--seed','0','--atlas','4096','--fov',str(math.radians(20)),'--band','1',
         '--webp','off','--require-gpu','--output',str(out)]
    with (RUNTIME/'.run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        t=time.time()
        print('Start',key,time.ctime(),flush=True)
        with (d/'pixal.log').open('w') as f:
            result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=d)
        print(key,result.returncode,time.time()-t,flush=True)
        if result.returncode==0 and out.exists():
            (d/'record.json').write_text(json.dumps(dict(seconds=round(time.time()-t,2),source=str(ref.relative_to(ROOT)),sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),options=cmd[5:-2],bytes=out.stat().st_size),indent=2))
