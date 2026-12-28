#!/bin/sh
# Renders everything the website shows, for the whole day at once: about 9 hours on an RTX 3050.
# Run from the project folder; running it again carries on where it stopped. BLENDER may point
# at another copy. Afterwards, or meanwhile, sh render/images.sh turns the layers into pictures.
# If shapes in the scene changed, also run scene.py with WHAT = shape, shape:club and
# shape:blocks (see scene.py).
BLENDER=${BLENDER:-/d/Blender/blender-5.3.1-windows-x64/blender.exe}
scene() { "$BLENDER" -b --python-exit-code 1 -P render/scene.py -- "$@" hours </dev/null 2>&1 | grep -E "\] saved|Error:|line [0-9]"; }
scene render/layers/skies 1600 1000 4 skies
scene render/layers 1600 1000 64 stills
echo "finished stills"
scene render/layers 1600 1000 64 all
echo "finished turn"
scene render/layers 1600 1000 64 aerial
echo "finished aerial"
scene render/layers 1600 1000 64 around
echo "finished around"
for block in C E D A B; do
  scene render/layers 1600 1000 64 "around:$block"
  echo "finished block $block"
done
for block in F A B C D E Club; do
  scene render/layers 1280 800 28 "flight:$block"
  echo "finished flight $block"
done
