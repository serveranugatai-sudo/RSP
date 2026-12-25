#!/bin/sh
# Renders everything the website shows: about 5 hours on an RTX 3050. Run from the project
# folder; running it again carries on where it stopped. BLENDER may point at another copy.
# Name times of day to render only those, in that order: sh render/all.sh night
# If shapes in the scene changed, also run scene.py with WHAT = shape (see scene.py).
BLENDER=${BLENDER:-/d/Blender/blender-5.3.1-windows-x64/blender.exe}
scene() { "$BLENDER" -b --python-exit-code 1 -P render/scene.py -- "$@" </dev/null 2>&1 | grep -E "\] saved|Error:|line [0-9]"; }
for look in ${@:-sunset day night}; do
  scene "render/frames/$look" 1600 1000 128 stills "$look"
  scene "render/frames/$look" 1600 1000 64 all "$look"
  scene "render/frames/$look" 1600 1000 64 aerial "$look"
  for block in F A B C D E Club; do
    scene "render/frames/$look" 1280 800 28 "flight:$block" "$look"
  done
  echo "finished $look"
done
