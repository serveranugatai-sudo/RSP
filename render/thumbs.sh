# Small pictures of each block for the list on the website, by day and by night.
# Run after render/images.sh: sh render/thumbs.sh
for look in forenoon:day night:night; do
  from=public/views/${look%:*}/small; to=public/thumbs/${look#*:}; mkdir -p "$to"
  for id in A B C D E F Club; do
    case $id in F) file=00; size=480:360 ;; Club) file=Club; size=480:360 ;; *) file=$id; size=168:126 ;; esac
    ffmpeg -v error -y -i "$from/$file.webp" -vf "crop=iw:iw*0.75:0:iw*0.09,scale=$size:flags=lanczos" -quality 78 "$to/$id.webp"
  done
done
