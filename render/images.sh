#!/bin/sh
# Turns render/frames into the website's pictures and flights. Run from the project folder:
# sh render/images.sh [day|sunset|night ...]. Finished files are skipped unless newer frames exist.
glow() { # A lens's soft glow round bright lights, gentler by day. Arguments: look, scale
  case $1 in day) a=0.10 b=0.10 ;; sunset) a=0.18 b=0.25 ;; *) a=0.30 b=0.40 ;; esac
  echo "format=gbrp,split[a][b];[b]curves=all='0/0 0.72/0 1/1',split[s][w];[s]gblur=sigma=$((4 * $2 / 100))[s1];[w]gblur=sigma=$((22 * $2 / 100))[w1];[a][s1]blend=all_mode=screen:all_opacity=$a[t];[t][w1]blend=all_mode=screen:all_opacity=$b,split[big][cut]"
}
picture() { # file, look
  name=$(basename "$1" .png); out="public/views/$2"
  [ "$out/small/$name.webp" -nt "$1" ] && return
  ffmpeg -v error -y -i "$1" -filter_complex "[0]$(glow "$2" 100);[cut]crop=1000:1000,scale=840:840:flags=lanczos[square]" \
    -map "[big]" -c:v libwebp -quality 78 -compression_level 6 "$out/large/$name.webp" \
    -map "[square]" -c:v libwebp -quality 72 -compression_level 6 "$out/small/$name.webp"
}
flight() { # block, look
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
for look in ${@:-day sunset night}; do
  mkdir -p "public/views/$look/large" "public/views/$look/small"
  running=0
  for file in "render/frames/$look"/*.png; do
    case $file in *fly-* | *.draft.png | *.with.png | *"*"*) continue ;; esac
    picture "$file" "$look" &
    running=$((running + 1))
    if [ "$running" -ge 4 ]; then wait; running=0; fi
  done
  wait
  for block in A B C D E F Club; do flight "$block" "$look"; done
done
