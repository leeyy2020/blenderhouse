"""Build the local synchronized v2 walk review using the same schematic as chapter 06."""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from showcase.build import route_svg
BASE=ROOT/'renders/ground-walk'
OUT=ROOT/'renders/ground-walk-v2'

def build(preview=False):
    data=json.loads((OUT/'path-check.json').read_text())
    assert data['frames']==1080 and data['nearer_than_255mm']==0
    if not preview:
        checks=json.loads((OUT/'成片检查.json').read_text())
        assert len(checks['videos'])==2
        for record in checks['videos']:
            assert record['decoded']==1080 and not record['duplicate_pairs']
            assert hashlib.sha256((OUT/record['name']).read_bytes()).hexdigest()==record['sha256']
    svg=route_svg(ROOT/'villa-concept/方案A/原片层级校准稿/布局示意/一层-修订.svg')
    html=(BASE/'index.html').read_text()
    start=html.index('<svg ',html.index('<div id="map">'))
    end=html.index('</svg>',start)+6
    html=html[:start]+svg.strip()+html[end:]
    html=html.replace('按新版场景坐标绘制','与 Blender 相机同步')
    html=html.replace('<strong>19.4</strong>',f"<strong>{data['step_m']:.1f}</strong>")
    html=re.sub('<option value="old".+?</option>\n','',html)
    html=html.replace('A 宅 <small>','叠墅漫游 <small>').replace('一层与后院</small>','一层与后院 · 组装复核</small>')
    html=html.replace('href="餐桌-新路线写实测试.mp4">餐桌写实小样','href="组装/plan.jpg">俯视渲染')
    html=html.replace('href="花束-同机位去闪对照.mp4">花束去闪对照','href="path-check.json">路径检查')
    html=html.replace('全程使用一台相机。切换版本会保留播放位置，可暂停逐帧查看转身和过门处。','入户门居中，左侧是阅读角，右侧是健身房。电梯在楼梯旁，朝餐厅开门。')
    if preview:
        html=re.sub('<option value="(?:film|natural)".+?</option>\n','',html)
        html=html.replace('一层-RoomTour.mp4','一层-连续运镜-60帧.mp4').replace('关键画面/0042-玄关.jpg','入户.jpg')
        html=html.replace('可对照写实成片和灰模预演，或切换到只保留环境声的版本。','灰模预演与相机轨迹同步播放。')
        html=html.replace('<a href="成片检查.json">成片检查 ↗</a>','')
    html=html.replace('id="film" playsinline controls','id="film" muted autoplay playsinline controls')
    js=(BASE/'viewer.js').read_text()
    js=js[:js.index('const ns=')]+"""const parts=[[0,'推门入户'],[6,'玻璃地面与阅读角'],[9.5,'绕过餐桌'],[11,'楼梯与电梯'],[12.7,'咖啡柜'],[14,'健身房'],[18,'餐桌与花束'],[23.3,'岛台与窗景'],[28,'穿过玻璃门'],[33.5,'伞下休息区']];
"""+js[js.index('const version='):]
    js=js.replace("old:['一层-连续运镜预演.mp4',30],","")
    for url in re.findall(r'(?:src|href|poster)="([^"]+)"',html):
        assert (OUT/url).is_file() or url=='viewer.js',url
    (OUT/'viewer.js').write_text(js)
    (OUT/'index.tmp').write_text(html)
    (OUT/'index.tmp').replace(OUT/'index.html')

if __name__=='__main__':build('--preview' in sys.argv)
