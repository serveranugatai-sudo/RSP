#!/bin/sh
# Turns render/layers into the website's pictures and flights, for every hour in hours.py.
# Run from the project folder, during or after all.sh: sh render/images.sh. Finished files are
# skipped unless newer layers exist, so it can run again to pick up what has been added.
PYTHON=${PYTHON:-/d/Blender/blender-5.3.1-windows-x64/5.3/python/bin/python.exe}
# ONLY=Club,club-01 limits it to those views.
AT_ONCE=${AT_ONCE:-3} # use 1 or 2 while rendering: each needs about 1.5 GB of memory
HOURS="night dawn sunrise morning forenoon noon afternoon golden sunset dusk"
glow() { # A lens's soft glow round bright lights, gentler by day. Arguments: hour, scale
  case $1 in night) a=0.30 b=0.40 ;; dawn | dusk) a=0.24 b=0.32 ;; sunrise | sunset) a=0.18 b=0.25 ;; glow) a=0 b=0.15 ;; *) a=0.10 b=0.10 ;; esac
  echo "format=gbrp,split[a][b];[b]curves=all='0/0 0.72/0 1/1',split[s][w];[s]gblur=sigma=$((4 * $2 / 100))[s1];[w]gblur=sigma=$((22 * $2 / 100))[w1];[a][s1]blend=all_mode=screen:all_opacity=$a[t];[t][w1]blend=all_mode=screen:all_opacity=$b,split[big][cut]"
}
picture() { # file, hour
  name=$(basename "$1" .png); out="public/views/$2"
  [ "$out/small/$name.webp" -nt "$1" ] && return
  for go in 1 2 3 4 5; do # Windows sometimes refuses to overwrite a file for a moment.
    ffmpeg -v error -y -threads 2 -i "$1" -filter_complex "[0]$(glow "$2" 100);[cut]crop=1000:1000,scale=840:840:flags=lanczos[square]" \
    -map "[big]" -c:v libwebp -quality 78 -compression_level 5 "$out/large/$name.webp" \
    -map "[square]" -c:v libwebp -quality 72 -compression_level 5 "$out/small/$name.webp" && break
    sleep 3
  done
}
flight() { # block, hour
  frames="render/frames/$2/fly-$1"; out="public/views/$2"
  [ "$1" = E ] && last=089 || last=053 # Block E's flight circles round, so it is longer.
  [ -f "$frames-$last.png" ] || return
  [ "$out/small/fly-$1-back.mp4" -nt "$frames-$last.png" ] && return
  tv="scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
  code="-c:v libx264 -preset slow -movflags +faststart -an -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv"
  ffmpeg -v error -y -framerate 30 -i "$frames-%03d.png" -filter_complex "[0]$(glow "$2" 80);[big]$tv,split[f][r];[r]reverse[back];[cut]crop=800:800,scale=720:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p,split[sf][sr];[sr]reverse[sback]" \
    -map "[f]" $code -crf 21 "$out/large/fly-$1.mp4" -map "[back]" $code -crf 21 "$out/large/fly-$1-back.mp4" \
    -map "[sf]" $code -crf 24 "$out/small/fly-$1.mp4" -map "[sback]" $code -crf 24 "$out/small/fly-$1-back.mp4"
}
i=0
while [ $i -lt "$AT_ONCE" ]; do
  for go in 1 2 3 4 5 6 7 8 9 10; do # It stops when memory runs short beside a render; what is finished is kept.
    "$PYTHON" render/mix.py render/layers render/layers/skies render/frames --share $i/$AT_ONCE ${ONLY:+--only "$ONLY"} && break
    sleep 20
  done &
  i=$((i + 1))
done
wait
for hour in $HOURS glow; do
  mkdir -p "public/views/$hour/large" "public/views/$hour/small"
  running=0
  for file in "render/frames/$hour"/*.png; do
    case $file in *fly-* | *.draft.png | *"*"*) continue ;; esac
    case ",${ONLY:-$(basename "$file" .png)}," in *",$(basename "$file" .png),"*) ;; *) continue ;; esac
    picture "$file" "$hour" &
    running=$((running + 1))
    if [ "$running" -ge "$AT_ONCE" ]; then wait; running=0; fi
  done
  wait
  for block in A B C D E F Club; do
    case ",$ONLY" in , | *",fly-$block-"*) flight "$block" "$hour" ;; esac
  done
done
