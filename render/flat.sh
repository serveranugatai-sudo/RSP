#!/bin/sh
# Turns the renders of Flat 1105 into the website's pictures. Run from the project folder after:
#   blender ... render/scene.py -- render/layers 6144 3072 48 "outlook:view-1105,19.5,-0.6,35.9;view-balcony,16.23,-5.77,35.9;view-balcony-corner,21.93,-4.24,35.9;view-balcony-club,23.93,0.22,35.9" day
#   blender ... render/flat.py -- render/layers/flat-1105 4096 2048 48 rooms
#   blender ... render/flat.py -- render/layers/flat-1105 1280 960 32 turn
#   blender ... render/flat.py -- render/layers/flat-1105 2440 2080 96 map
# Finished pictures are skipped unless the render is newer.
from=${1:-render/layers/flat-1105}; to=public/flat/1105; mkdir -p "$to/large" "$to/small"
n=0
for file in "$from"/*.png; do
  name=$(basename "$file" .png)
  case $name in *.draft) continue ;; turn-*) size=800:600 good=80 less=74 ;; map) size=976:832 good=90 less=84 ;; *) size=3072:1536 good=90 less=84 ;; esac
  [ "$to/small/$name.webp" -nt "$file" ] && continue
  ffmpeg -v error -y -threads 2 -i "$file" -c:v libwebp -quality $good -compression_level 5 "$to/large/$name.webp" \
    -vf "scale=$size:flags=lanczos" -c:v libwebp -quality $less -compression_level 5 "$to/small/$name.webp" &
  n=$((n + 1)); [ $((n % 4)) -eq 0 ] && wait
done
wait
# The small picture that leads here from floor 11.
[ -f "$to/small/drawing.webp" ] && ffmpeg -v error -y -i "$to/large/drawing.webp" -vf "v360=e:flat:yaw=52:pitch=-6:h_fov=78:v_fov=62:w=480:h=360" -quality 80 "$to/card.webp"
