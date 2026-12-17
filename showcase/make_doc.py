"""Generate the speaking copy from the same source as the web presentation."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from build import texts, OUT
doc=Document()
doc.core_properties.title='走进视频，再拍一遍'
doc.core_properties.subject='北大 AI 创业训练营五分钟面试稿'
doc.core_properties.author=''
section=doc.sections[0]
section.page_width=Inches(8.5);section.page_height=Inches(11)
section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
section.header_distance=Inches(.48);section.footer_distance=Inches(.47)
ink='151D19';green='2B5E51';gray='54625B'
def style(name,size,cjk,bold=False,color=ink,before=0,after=6,spacing=1.1):
 st=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
 st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor.from_string(color);st.font.bold=bold
 st.font.italic=False
 rpr=st.element.get_or_add_rPr()
 fonts=rpr.find(qn('w:rFonts'))
 for attr in list(fonts.attrib):
  if 'theme' in attr.lower():del fonts.attrib[attr]
 for attr in ['ascii','hAnsi','cs']:fonts.set(qn('w:'+attr),'Times New Roman')
 fonts.set(qn('w:eastAsia'),cjk)
 lang=OxmlElement('w:lang');lang.set(qn('w:val'),'en-US');lang.set(qn('w:eastAsia'),'zh-CN');rpr.append(lang)
 p=st.paragraph_format;p.space_after=Pt(after);p.space_before=Pt(before);p.line_spacing=Pt({'Normal':16,'Heading 1':21,'Cue':15,'Title':25,'Running':14}[name])
 p.keep_together=True;p.widow_control=True
 if name in ('Title','Heading 1','Cue'):p.keep_with_next=True
 for border in st.element.xpath('./w:pPr/w:pBdr'):border.getparent().remove(border)
 return st
style('Normal',12,'Songti SC',after=4)
style('Title',18,'PingFang SC',True,'000000',0,5)
style('Heading 1',15,'PingFang SC',True,'000000',9,3)
style('Cue',10.5,'PingFang SC',False,green,0,4)
style('Running',10,'PingFang SC',False,gray,0,0)
def tab(p):
 p.paragraph_format.tab_stops.add_tab_stop(Inches(6.5),WD_TAB_ALIGNMENT.RIGHT)
 p.add_run('\t')
header=section.header.paragraphs[0];header.style='Running';header.add_run('北大 AI 创业训练营');tab(header);header.add_run('五分钟项目面试稿')
footer=section.footer.paragraphs[0];footer.style='Running';footer.add_run('叠墅漫游 · AI 三维创作手记');tab(footer)
num=OxmlElement('w:fldSimple');num.set(qn('w:instr'),'PAGE');footer._p.append(num)
def boldpart(txt,phrase):
 p=doc.add_paragraph()
 if phrase and phrase in txt:
  a,b=txt.split(phrase,1);p.add_run(a);p.add_run(phrase).bold=True;p.add_run(b)
 else:p.add_run(txt)
 return p
doc.add_paragraph('走进视频，再拍一遍','Title')
hints=['自己走进去，再拍一遍','楼梯和电梯挨在一起','那道缝，得留着','四分四十六秒','楼梯和电梯就能同时入镜了','先转头看一眼，脚才跟过去','带着第二段视频回来']
for i,row in enumerate(texts()):
 h=doc.add_paragraph(style='Heading 1')
 if i==4:h.paragraph_format.page_break_before=True;h.paragraph_format.space_before=Pt(0)
 h.add_run(row['start']+'　');h.add_run(row['head'])
 doc.add_paragraph('画面 '+str(i+1)+'　'+row['cue'],style='Cue')
 for p in row['paragraphs']:boldpart(p,hints[i])
OUT.mkdir(exist_ok=True)
doc.save(OUT/'北大AI创业训练营-五分钟面试稿.docx')
