#!/bin/bash
# bash uret.sh <klasör> : kareleri iki parça halinde çeker, sesi üretir, <klasör>/reel.mp4 yazar
set -e
cd "$(dirname "$0")"; K=$1; N=$(python3 -c "import json;print(json.load(open('$K/zaman.json'))['n'])"); Y=$((N/2))
node cek.js $K p1.mp4 0 $Y > $K/r1.log 2>&1 & A=$!
node cek.js $K p2.mp4 $Y $N > $K/r2.log 2>&1 & B=$!
python3 ses.py $K 2>/dev/null
ffmpeg -y -loglevel error -i $K/ham.wav -af "highpass=f=35,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100" $K/ses.wav
wait $A; wait $B
printf "file 'p1.mp4'\nfile 'p2.mp4'\n" > $K/l.txt
ffmpeg -y -loglevel error -f concat -i $K/l.txt -i $K/ses.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 23 -maxrate 6M -bufsize 10M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 160k -shortest -movflags +faststart $K/tmp_reel.mp4
mv $K/tmp_reel.mp4 $K/reel.mp4; rm -f $K/ham.wav; echo "hazır $K"
