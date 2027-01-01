#!/bin/zsh
# The reveal carousel's stills: every Gen 2.0 character as the film's own clerk (same widget, light, framing and pose:
# part=pitch, frame 180, the clerk idle), on white and on black, then matted to transparent PNGs by reveal-cast-matte.py.
# Needs the film served on 8150 (vite-export-server.mjs). Luca and Marc stay out: they are two customers' clerks.
#   zsh film/scripts/capture-reveal-cast.sh <work dir> [id ...]
cd ${0:A:h}/../..
W=${1:?work dir}; shift
ids=($@); (( $#ids )) || ids=(yusuke will amber zuri teo kiran omar yue carmen victor leila matt echo)
mkdir -p $W
one() {
  local id=$1 bg=$2 extra=$3 name=$4
  [[ -f $W/$name.png ]] && return
  EXPORT_TIMEOUT_MS=300000 node film/scripts/export-ad-1.mjs --cta ea --part pitch --resolution 1920x1080 --frames 180-180 --codec h264 --widget local \
    --url "http://127.0.0.1:8150/?revealAvatar=$id&bustCapture=$bg$extra" --out $W/tmp-$name > $W/$name.log 2>&1
  cp $W/tmp-$name/frames/frame-000180.png $W/$name.png && rm -rf $W/tmp-$name && echo "$name ok" || echo "$name FAIL"
}
one $ids[1] white '&bustBox=1' box   # the clerk's canvas painted red: its rectangle in the frame
for id in $ids; do
  for bg in white black; do
    one $id $bg '' $id-$bg &
    while (( ${#jobstates} >= 3 )); do sleep 1; done
  done
done
wait
echo DONE
