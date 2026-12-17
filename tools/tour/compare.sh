#!/bin/sh
# Use the exact same camera, crop, tone map and playback speed on each side.
set -eu
cd "$(dirname "$0")/../.."
font="/System/Library/Fonts/Supplemental/Songti.ttc"
ffmpeg -v error -y -nostdin -framerate 15 -start_number 163 -i work/tour/master/%04d.png \
       -framerate 15 -start_number 163 -i work/walk/petals-stable/%04d.png \
       -filter_complex "[0:v]trim=end_frame=53,crop=672:790:300:696,crop=580:528:92:96[left];[1:v]crop=580:528:92:96[right];[left][right]hstack=inputs=2:shortest=1,pad=1160:596:0:68:color=0x202522,drawbox=x=579:y=0:w=2:h=596:color=0x202522:t=fill,drawtext=fontfile='$font':text='原版   ·   半速':fontsize=27:fontcolor=0xf4f0e9:x=290-tw/2:y=20,drawtext=fontfile='$font':text='去闪测试   ·   半速':fontsize=27:fontcolor=0xf4f0e9:x=870-tw/2:y=20,format=yuv420p[out]" \
       -map '[out]' -frames:v 53 -an -c:v libx264 -crf 12 -preset medium -movflags +faststart 'renders/ground-walk/花束-同机位去闪对照.mp4'

