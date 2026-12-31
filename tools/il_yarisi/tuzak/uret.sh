#!/bin/bash
# bash tuzak/uret.sh <klasör> : tuzak soru videosu (ayar.json → <klasör>/reel.mp4)
cd "$(dirname "$0")/.."; K=$1; python3 tuzak/ses2.py $K && ffmpeg -y -loglevel error -i $K/ham.wav -af "highpass=f=35,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100" $K/ses.wav
N=$(python3 -c "import json;print(round(json.load(open('$K/ayar.json'))['bit']*30))"); Y=$((N/2)); rm -f $K/p1.mp4 $K/p2.mp4
node cekt2.js $K p1.mp4 0 $Y > $K/r1.log 2>&1 & node cekt2.js $K p2.mp4 $Y $N > $K/r2.log 2>&1 & wait
printf "file 'p1.mp4'\nfile 'p2.mp4'\n" > $K/l.txt
ffmpeg -y -loglevel error -f concat -i $K/l.txt -i $K/ses.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 20 -maxrate 10M -bufsize 16M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 160k -shortest -movflags +faststart $K/reel.mp4 && echo hazır $K $N
