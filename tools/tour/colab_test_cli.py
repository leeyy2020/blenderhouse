"""Run the six-frame check on a newly created Colab GPU using Google's official CLI.

Uses the current CLI login, transfers only this scene and the Blender script, and
releases only the runtime it created. Never changes local production frames.
"""
from __future__ import annotations
from pathlib import Path
import sys,time,secrets,hashlib,shutil,json,subprocess,statistics,re,tempfile
ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work/walk/cloud'
W.mkdir(parents=True,exist_ok=True)
scene=ROOT/'renders/ground-walk/一层连续漫游.blend'
nb=json.loads((scene.parent/'Colab-GPU试算.ipynb').read_text())
cells=[''.join(x['source']) for x in nb['cells'] if x['cell_type']=='code']
cli=shutil.which('colab') or str(Path.home()/'.cache/blenderhouse-colab/bin/colab')
name='roomwalk-'+secrets.token_hex(4)
def call(*args,timeout=300):
    t=time.monotonic()
    p=subprocess.run([cli,*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,timeout=timeout)
    output=re.sub(r'https?://\S+', '[link]', p.stdout)
    if 'authorize colab-cli' in output:raise RuntimeError('Colab is waiting for user sign-in.')
    if output.strip():print(output[-1700:].strip(),flush=True)
    if p.returncode:raise RuntimeError(f'colab {args[0]} failed with status {p.returncode}')
    return output
def execute(source):
    with tempfile.NamedTemporaryFile(mode='w',suffix='.py') as f:
        f.write(source);f.flush()
        return call('exec','-s',name,'--timeout','240','-f',f.name,timeout=500)
def transfer():
    digest=hashlib.sha256(scene.read_bytes()).hexdigest()
    if digest not in cells[2]:raise ValueError('Scene and benchmark must have identical hashes')
    step=8*1024*1024
    with tempfile.TemporaryDirectory() as folder,scene.open('rb') as f:
        k=0
        while chunk:=f.read(step):
            p=Path(folder)/f'part{k:02}.bin'
            p.write_bytes(chunk)
            for attempt in range(3):
                try:
                    call('upload','-s',name,str(p),'/content/'+p.name)
                    break
                except (RuntimeError,subprocess.TimeoutExpired):
                    if attempt>=2:raise
                    time.sleep(2)
            print('SCENE',f.tell(),'/',scene.stat().st_size,flush=True)
            k+=1
    execute(f"""
scene=base/'walk.blend'
with scene.open('wb') as f:
    for i in range({k}):
        with Path('/content/part%02d.bin'%i).open('rb') as piece:
            shutil.copyfileobj(piece,f)
assert sha(scene)=={digest!r}, 'Transfer checksum failed'
print('MATCH',scene.stat().st_size)
""")
def test():
    global_start=time.monotonic()
    print('REQUESTING',name,flush=True)
    call('new','-s',name,'--gpu','T4')
    try:
        execute(cells[0].replace('from google.colab import files',''))
        execute(cells[1])
        ready=time.monotonic()
        transfer()
        uploaded=time.monotonic()
        execute(cells[3])
        try:
            execute(cells[4].split('im=Image.open')[0])
        except RuntimeError:
            execute(cells[4].split('im=Image.open')[0].replace("backend='OPTIX'","backend='CUDA'"))
        execute("""
result={'timings':timings,'seconds_per_frame':cost,'mb_per_frame':mb,'sha256':{p.name:sha(p) for p in sample.glob('*.png')}}
Path('/content/result.json').write_text(json.dumps(result))
for p in sample.glob('*.png'):shutil.copyfile(p,'/content/'+p.name)
""")
        rendered=time.monotonic()
        call('download','-s',name,'/content/result.json',str(W/'result.json'))
        r=json.loads((W/'result.json').read_text())
        for i in range(559,565):
            p=W/f'{i:04}.png'
            call('download','-s',name,'/content/'+p.name,str(p))
            assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'][p.name]
        r.update(ready_s=round(ready-global_start,2),upload_s=round(uploaded-ready,2),
                 execution_s=round(rendered-uploaded,2),download_s=round(time.monotonic()-rendered,2))
        (W/'timing.json').write_text(json.dumps(r,indent=2))
        print('BENCHMARK_COMPLETE',r['seconds_per_frame'],flush=True)
    finally:
        call('stop','-s',name)
        print('RELEASED',name,flush=True)
if __name__=='__main__':test()

