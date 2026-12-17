"""Package the read-only, manually run Blender GPU timing check for Colab."""
from pathlib import Path
import json,hashlib
import nbformat as nb
ROOT=Path(__file__).resolve().parents[2]
O=ROOT/'renders/ground-walk'
SCENE=O/'一层连续漫游.blend'
digest=hashlib.sha256(SCENE.read_bytes()).hexdigest()
worker=Path(__file__).with_name('colab_render.py').read_text()
doc=nb.v4.new_notebook()
doc.metadata.update({'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'colab':{'name':'一层漫游 · GPU 试算.ipynb','provenance':[]}})
m=lambda s:doc.cells.append(nb.v4.new_markdown_cell(s.strip()))
c=lambda s:doc.cells.append(nb.v4.new_code_cell(s.strip()))
m("""
# 一层漫游 · Colab GPU 试算

在 Colab 中选择带 GPU 的运行时，逐格运行。先核对显卡，随后由你选择是否上传打包了贴图的一层工程。上传会将工程和内嵌素材传至 Google 运行时。笔记本不挂载云盘，不需要同步本机目录或登录其他服务。使用结束后可从 Colab 菜单断开连接并删除运行时。

本机使用 Blender 5.3.1 和 Metal。云端测试相同的 1080 × 1920、32 采样、30 fps 时间线，保留原相机、动态曝光和快门。GPU 负责路径追踪，CPU 进行高质量 OpenImageDenoise 降噪。输出是未做时间滤波与调色的原始帧。不同设备的浮点计算和降噪可能产生差异，先对比第 560 帧。

参考 [Google Colab 使用限制](https://research.google.com/colaboratory/faq.html) 与 [Blender 官方发行目录](https://download.blender.org/release/Blender5.3/)。在免费运行时中勿将笔记本用作分布式渲染节点。此文件独立运行，不连接或控制本地渲染队列。
""")
m("## 1　核对实际分配的 GPU 和剩余空间")
c("""
from pathlib import Path
import shutil, subprocess, hashlib, statistics, time, json, zipfile, sys
from IPython.display import display
from PIL import Image
from google.colab import files
base=Path('/content/ground_walk')
base.mkdir(exist_ok=True)
if not shutil.which('nvidia-smi'):
    raise RuntimeError('当前运行时没有检测到 NVIDIA GPU。请在运行时设置里查看硬件加速器。')
print(subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.free,driver_version','--format=csv'],text=True))
print('可用磁盘',round(shutil.disk_usage(base).free/2**30,1),'GiB')
""")
m("## 2　下载并校验 Blender 官方 Linux 安装包")
c("""
from urllib.request import urlretrieve
package='blender-5.3.1-linux-x64'
archive=base/(package+'.tar.xz')
expected='32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe'
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()
if not archive.is_file() or sha(archive)!=expected:
    urlretrieve('https://download.blender.org/release/Blender5.3/'+archive.name,archive)
if sha(archive)!=expected:raise ValueError('Blender 安装包校验失败')
app=base/package/'blender'
if not app.exists():
    subprocess.run(['tar','-xJf',str(archive),'-C',str(base)],check=True)
missing=[r.strip() for r in subprocess.check_output(['ldd',str(app)],text=True).splitlines() if 'not found' in r]
if missing:
    print(missing)
    subprocess.run(['apt-get','update','-qq'],check=True)
    subprocess.run(['apt-get','install','-y','-qq','libxrender1','libxi6','libxkbcommon0','libxfixes3','libxxf86vm1','libxinerama1','libsm6','libgl1','libegl1'],check=True)
print(subprocess.check_output([str(app),'--version'],text=True).splitlines()[0])
""")
m("## 3　选择本地的「一层连续漫游.blend」\n\n只选择当前工程，大小约 206 MiB。上传并通过校验后可继续。")
c("""
scene=base/'walk.blend'
scene_hash='DIGEST'
if not scene.is_file() or sha(scene)!=scene_hash:
    chosen=files.upload()
    assert len(chosen)==1, '只选一个 .blend 文件'
    raw=next(iter(chosen.values()))
    if hashlib.sha256(raw).hexdigest()!=scene_hash:
        raise ValueError('文件和已确认的一层工程不同，请核对工程版本。')
    scene.write_bytes(raw)
    del raw,chosen
print('工程校验通过',scene.stat().st_size)
""".replace('DIGEST',digest))
m("## 4　配置 Blender GPU 试算\n\n选择设备时先尝试 OptiX。若驱动不兼容，下一格会显示错误，可以改用 CUDA 重试。")
c("code_path=base/'cycles_gpu.py'\ncode_path.write_text("+repr(worker)+",encoding='utf-8')\n"+"""
def run_blender(start,end,backend,folder):
    assert 1<=start<=end<=1080 and backend in ('OPTIX','CUDA')
    folder.mkdir(exist_ok=True)
    cmd=[str(app),'-b','--factory-startup','--disable-autoexec','-noaudio','--python-exit-code','1',str(scene),
         '-P',str(code_path),'--',str(folder),str(start),str(end),backend]
    records=[]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
        with (folder/'blender.log').open('a') as log:
            for line in proc.stdout:
                log.write(line)
                if line.startswith('TIMING '):records.append(json.loads(line.split(' ',1)[1]))
                if line.startswith(('TIMING ','RENDER_DEVICE','EXISTS','Error','Traceback')):print(line.rstrip())
        status=proc.wait()
    if status:
        print((folder/'blender.log').read_text()[-1800:])
        raise RuntimeError('Blender 渲染失败，请检查 GPU 和可用显存。')
    return records
""")
m("## 5　试算连续 6 帧，排除首帧的启动与缓存开销")
c("""
backend='OPTIX' # 可改为 CUDA
sample=base/('test_'+backend)
records=run_blender(559,564,backend,sample)
timings=[json.loads(line.split(' ',1)[1]) for line in (sample/'blender.log').read_text().splitlines() if line.startswith('TIMING ')]
warm=[r for r in timings if r['frame']!=559]
cost=statistics.median(r['seconds'] for r in warm)
mb=statistics.mean(r['bytes'] for r in warm)/1e6
print(f'预热后每帧中位耗时 {cost:.2f} 秒，PNG 平均 {mb:.2f} MB')
im=Image.open(sample/'0560.png');im.load()
assert im.size==(1080,1920)
display(im.resize((405,720)))
""")
m("## 6　估算一次独立片段的传输和渲染时间\n\n根据实际连接修改下载速度和本机耗时。下面的时间不含安装、上传工程和末端处理。")
c("""
count=120
local_seconds=3.0
download_mbps=50
print(f'本机约 {local_seconds*count/60:.1f} 分钟')
print(f'云端计算及回传约 {(cost+mb*8/download_mbps)*count/60:.1f} 分钟，预计下载 {count*mb/1000:.2f} GB')
""")
m("## 7　可选，手动导出一段测试帧\n\n默认仅下载试算结果。需要独立试渲其他区间时，先核对本次 Colab 可用资源与使用限制，再填写区间。压缩包仅包含 PNG 和校验清单，下载后再决定是否使用。")
c("""
first,last=559,564
folder=sample
if (first,last)!=(559,564):
    folder=base/f'sequence_{backend}'
    run_blender(first,last,backend,folder)
result=base/f'walk-{first:04}-{last:04}.zip'
manifest={'blend_sha256':scene_hash,'backend':backend,'first':first,'last':last,'sha256':{}}
with zipfile.ZipFile(result,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
    for i in range(first,last+1):
        p=folder/f'{i:04}.png'
        with Image.open(p) as im:
            assert im.size==(1080,1920)
            im.verify()
        manifest['sha256'][p.name]=sha(p)
        z.write(p,p.name)
    z.writestr('frames.json',json.dumps(manifest,indent=2))
print(result.name,round(result.stat().st_size/1e6,2),'MB')
files.download(str(result))
""")
for i,cell in enumerate(doc.cells):
    cell.id='walk-%02d'%i
    if cell.cell_type=='code':compile(cell.source,cell.id,'exec')
nb.validate(doc)
nb.write(doc,O/'Colab-GPU试算.ipynb')
print('Validated',len(doc.cells),'cells',digest)

