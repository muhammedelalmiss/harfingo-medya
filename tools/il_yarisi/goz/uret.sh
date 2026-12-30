#!/bin/bash
# bash goz/uret.sh a|b <klasör> : gözlem videosu (kareler + ses → <klasör>/reel.mp4)
cd "$(dirname "$0")/.."; K=$2; C=cek$1.js; N=$(python3 -c "import soundfile as s;f=s.info('$K/ses.wav');print(round(f.duration*30))"); Y=$((N/2))
node $C $K p1.mp4 0 $Y > $K/r1.log 2>&1 & node $C $K p2.mp4 $Y $N > $K/r2.log 2>&1 & wait
printf "file 'p1.mp4'\nfile 'p2.mp4'\n" > $K/l.txt
ffmpeg -y -loglevel error -f concat -i $K/l.txt -i $K/ses.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 20 -maxrate 10M -bufsize 16M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 160k -shortest -movflags +faststart $K/reel.mp4; echo hazır $K $N
