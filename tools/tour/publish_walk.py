"""Switch the local review page to the finished movie only after both editions pass checks."""
from pathlib import Path
import json, re
ROOT=Path(__file__).resolve().parents[2]
O=ROOT/'renders/ground-walk'
def update(html):
    if 'id="versions"' in html:return html
    html=html.replace('一层步行预演 · A 宅','从玄关到后院 · 一层 Room Tour')
    html=html.replace('href="一层-连续运镜-60帧.mp4" download>保存预演 ↓','href="一层-RoomTour.mp4" download>保存视频 ↓')
    html=html.replace('</style>','''#versions{font:13px/1.5 inherit;font-family:inherit;font-size:13px;color:var(--jade);padding:6px 8px;border-radius:6px;background:#fff;border:1px solid var(--line);max-width:65%}
#versions:focus-visible{outline:2px solid #cc713d;outline-offset:2px}
@media(max-width:440px){#versions{font-size:12px}.versionsTitle{font-size:15px}}
</style>'''.replace('font:13px/1.5 inherit;',''))
    html=re.sub(r'<div class="bar"><h1>运镜预演</h1>.*?</div></div>',
        '''<div class="bar"><h1 class="versionsTitle">一层漫游</h1><select id="versions" aria-label="选择视频版本">
<option value="film" selected>写实 · 配乐与标注</option>
<option value="natural">写实 · 无字幕环境声</option>
<option value="new">灰模 · 60 帧预演</option>
<option value="old">灰模 · 30 帧初版</option>
</select></div>''',html)
    html=html.replace('poster="入户.jpg" src="一层-连续运镜-60帧.mp4" aria-label="一层灰模连续步行预演"',
                      'poster="关键画面/0042-玄关.jpg" src="一层-RoomTour.mp4" aria-label="从玄关到后院，连续步行 36 秒"')
    html=html.replace('灰模预演　·　36 秒','一镜到底　·　36 秒').replace('href="preview-check.json">检查记录','href="成片检查.json">成片检查')
    html=html.replace('灰模省略了镜面反射和部分细纹。','可对照写实成片和灰模预演，或切换到只保留环境声的版本。')
    return html
def main():
    data=json.loads((O/'成片检查.json').read_text())
    assert len(data['videos'])==2
    for video in data['videos']:
        assert video['decoded']==1080 and video['bytes']==(O/video['name']).stat().st_size
    html=update((O/'index.html').read_text())
    assert 'id="versions"' in html and 'src="一层-RoomTour.mp4"' in html
    for url in re.findall(r'(?:src|href|poster)="([^"]+)"',html):
        assert (O/url).exists(),url
    temp=O/'index.tmp'
    temp.write_text(html)
    temp.replace(O/'index.html')
    print('Updated local viewing page')
if __name__=='__main__':main()

