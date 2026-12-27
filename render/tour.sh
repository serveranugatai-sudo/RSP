#!/bin/sh
# Turns the ground tour's layers into the website's all-round pictures, for every hour in hours.py.
# Run from the project folder, after: scene.py -- render/layers/ground 4096 2048 40 stand hours
PYTHON=${PYTHON:-/d/Blender/blender-5.3.1-windows-x64/5.3/python/bin/python.exe}
# Large pictures: about 3 GB of memory, so not beside a render.
"$PYTHON" render/mix.py render/layers/ground render/layers/skies render/frames/ground
for hour in night dawn sunrise morning forenoon noon afternoon golden sunset dusk; do
  mkdir -p "public/tour/large/$hour" "public/tour/small/$hour"
  case $hour in night) a=0.26 b=0.32 ;; dawn | dusk) a=0.20 b=0.26 ;; sunrise | sunset) a=0.14 b=0.18 ;; *) a=0.06 b=0.06 ;; esac
  for file in render/frames/ground/$hour/*.png; do
    name=$(basename "$file" .png)
    [ "public/tour/small/$hour/$name.webp" -nt "$file" ] && continue
    # The glow round bright lights, as in images.sh. The picture's ends meet behind the viewer, so each
    # side first gets a strip of the other and the glow runs on across the join.
    ffmpeg -v error -y -threads 3 -i "$file" -filter_complex "[0]format=gbrp,split=3[l][m][r];[r]crop=iw/16:ih:iw-iw/16:0[r1];[l]crop=iw/16:ih:0:0[l1];[r1][m][l1]hstack=3,split[a][b];[b]curves=all='0/0 0.72/0 1/1',split[s][w];[s]gblur=sigma=5[s1];[w]gblur=sigma=26[w1];[a][s1]blend=all_mode=screen:all_opacity=$a[t];[t][w1]blend=all_mode=screen:all_opacity=$b,crop=iw*8/9:ih,split[big][cut];[cut]scale=3072:1536:flags=lanczos[small]" \
      -map "[big]" -c:v libwebp -quality 84 -compression_level 5 "public/tour/large/$hour/$name.webp" \
      -map "[small]" -c:v libwebp -quality 78 -compression_level 5 "public/tour/small/$hour/$name.webp"
  done
done
