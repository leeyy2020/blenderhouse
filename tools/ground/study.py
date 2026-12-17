"""Separate, non-commercial experiment: speed and topology of four-step single-view reconstruction.
Run separately from the asset build. Its outputs are excluded from the production library.
"""
from pathlib import Path
import subprocess,sys,statistics,time,shutil,os
from gpu_sample import sample
ROOT=Path(__file__).resolve().parents[2]
F=ROOT.parent/'FLiTo-test'
D=ROOT/'research'/'four-step'
inputs=[]
for key in ('G060','G020','G055','G008','G071'):
    d=D/key
    d.mkdir(exist_ok=True,parents=True)
    dest=d/'input.png'
    shutil.copyfile(ROOT/'references'/key/'generated'/(key+'-01.png'),dest)
    inputs.append(str(dest))
# Do not compete with active shape/material inference. Start during CPU-only remeshing.
buf=[]
while True:
    load=sample()
    if (ROOT/'work/ground/G008/record.json').exists():break
    buf=(buf+[load if load is not None else 100])[-6:]
    if len(buf)==6 and statistics.mean(buf)<38:break
    time.sleep(2)
print('Starting isolated test',time.ctime(),buf,flush=True)
env=dict(os.environ,F=str(F),REPO=str(F/'runtime/ml-flito'),MD=str(F/'runtime/weights'))
cmd='source "$F/runtime/paths.sh"; exec "$FE/bin/python" -u "$F/runtime/evaluate.py" --variant 4step --seed 0 --sdf-only "$@"'
subprocess.run(['/bin/zsh','-c',cmd,'eval',*inputs],env=env,cwd=F,check=True)

