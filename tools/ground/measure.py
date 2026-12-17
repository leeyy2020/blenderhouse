"""Summarize the local, offline reconstruction experiment. No model or weights in this script."""
import csv, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'research'/'four-step'
rows=[];cards=[]
for k,label in [('G060','图中桌面的薄边有局部悬片和反光残影。'),('G020','座背之间的连接处与椅脚需检查。'),('G055','白色软包主体可辨，边缘能看到零散片段。'),('G008','侧面有一块突起，端部还有暗色边缘。'),('G071','可辨别灯罩底部和四条细杆，底板仍有细小碎片。')]:
    p=D/k/'4step'
    a=json.loads((p/'results.json').read_text())
    m=json.loads((p/'sdf.metrics.json').read_text())
    assert a['steps']==4 and a['input_sha256']==hashlib.sha256((p.parent/'input.png').read_bytes()).hexdigest()
    assert m['sha256']==a['sdf']['sha256']==hashlib.sha256((p/'sdf.glb').read_bytes()).hexdigest()
    name=json.loads((ROOT/'references'/k/'reference.json').read_text())['name']
    t=a['preprocess']+a['runs'][0]['wall']+a['sdf']['decode_wall']
    other=ROOT/'work'/'ground'/k/'record.json'
    seconds='—'
    if other.exists():
        ref=json.loads(other.read_text())
        assert ref['sha256']==a['input_sha256']
        seconds=ref['seconds']
    rows.append([k,name,round(t,2),m['triangles'],m['parts'],m['largest_part_pct'],m['boundary_edges'],seconds,label])
    imgs=''.join(f'<a href="{k}/{s}"><img src="{k}/{s}" alt="{cap}"><small>{cap}</small></a>' for cap,s in [('输入图','input.png'),('FLiTo 正向','4step/front.jpg'),('FLiTo 斜后方','4step/reverse.jpg')])
    cards.append(f'<article><h2>{k}　{name}　<small>{t:.2f} 秒</small></h2><div>{imgs}</div><p>{label}　<a href="{k}/4step/sdf.glb" download>实验网格 GLB ↓</a>　<a href="{k}/4step/results.json">运行数据</a></p></article>')
with (D/'timing.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['编号','物品','FLiTo SDF 核心阶段合计秒','三角面','连通片','最大片面数占比 %','开口边','同图 Pixal3D 4K 端到端秒','观察'])
    w.writerows(rows)
head="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>FLiTo · 4 步单图实验</title>
<style>*{box-sizing:border-box}body{margin:30px auto 64px;width:min(1180px,92%);color:#24352f;background:#f9f9f5;font:15px/1.65 system-ui,sans-serif}h1{font-size:32px}h2{font-size:20px}h1,h2,p{margin:10px 0}p{color:#435950;max-width:98ch}small{font-size:13px;color:#516b60}a{color:#256047;text-underline-offset:4px}div{display:flex;gap:12px}div a{width:33%;min-width:0;text-align:center}img{width:100%;aspect-ratio:1.32;object-fit:contain;background:#e9e8e4;border-radius:7px;display:block}article{padding:18px 0;border-bottom:1px solid #c8d2c9}section{overflow-x:auto}table{width:100%;text-align:left;white-space:nowrap;border-collapse:collapse}td,th{border-bottom:1px solid #d7ded3;padding:10px}th{background:#e2eae3}</style>
<h1>FLiTo 4 步 · 单图网格研究测试</h1>
<p>Apple M5 Max 128 GB　·　DMD 初始化　·　种子 0　·　518 × 518 输入　·　SDF 顶点色</p>
<p>使用同一进程依次测试五组外形，考察几何连通性和速度。仅供研究评估，见 <a href="LICENSE_MODEL">Apple 模型许可</a>。输出单独保存，未并入陈设工程。</p>
<section><table><tr><th>编号</th><th>物品</th><th>FLiTo 秒</th><th>三角面</th><th>连通片</th><th>最大片占比 %</th><th>开口边</th><th>Pixal3D 秒</th></tr>"""
tail="""</table></section><p>FLiTo 计时合并图像预处理、高斯推理与保存、SDF 解码及输出，不含依赖导入、模型初始化和辅助文件整理。G060 为首次推理。Pixal3D 计时从进程启动到带 UV 和 4K 贴图的 GLB 写出。两者的输出与计时口径不同，且当时有并行任务，每件只测了一次。</p>
<p>最大片占比按重合点合并后的相连三角面计算。小碎片和开口边会增加修补工作量。没有任何一件样本被用作真实尺寸的测量基准。<a href="timing.csv">下载记录 CSV</a></p>"""
(D/'index.html').write_text(head+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row[:-1])+'</tr>' for row in rows)+tail+''.join(cards)+'</html>')

