"""Finish the two-second, full-size excerpt from the continuous 3D walk."""
from finish import gradefilter, run, W, ROOT, Path
dest=ROOT/'renders/ground-walk'
src=ROOT/'work/walk/table-stable'
assert all((src/f'{f:04}.png').exists() for f in range(537,603))
# The three extra frames on each side support motion-aware filtering.
filt=gradefilter(2,True).replace('unsharp=5:5:0.35:3:3:0.04','unsharp=5:5:0.18:3:3:0.02')
out=dest/'餐桌-新路线写实测试.mp4'
run(['-framerate','30','-start_number',540,'-i',src/'%04d.png','-frames:v',60,'-an','-vf',filt,
     '-c:v','libx264','-preset','medium','-crf',13,'-threads',7,'-pix_fmt','yuv420p','-color_primaries','bt709',
     '-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',out])
run(['-ss','0.66','-i',out,'-frames:v',1,'-q:v',1,dest/'餐桌-写实测试.jpg'])

