#!/bin/zsh
# The characters that go by in the reveal, each doing its gesture: every film frame of it (part=pitch, frames 112-167, the
# same widget, light and framing as the film's clerk), on white and on black, then packed by reveal-cast-matte.py into one
# transparent sheet each. Needs the film served on 8150 (vite-export-server.mjs).
# Luca and Marc stay out: they are two customers' clerks.
#   zsh film/scripts/capture-reveal-gestures.sh <work dir> [id:gesture ...]
cd ${0:A:h}/../..
W=${1:?work dir}; shift
cast=($@); (( $#cast )) || cast=(will:charge_up carmen:waving omar:thumbsup yue:beckon echo:dancing_hiphop_wave zuri:waving matt:thumbsup leila:waving)
mkdir -p $W
one() {
  local id=${1%%:*} gesture=${1#*:} bg=$2 out=$W/${1%%:*}-$2
  [[ -d $out ]] && return
  EXPORT_TIMEOUT_MS=300000 node film/scripts/export-ad-1.mjs --cta ea --part pitch --resolution 1920x1080 --frames 112-167 --codec h264 --widget local \
    --url "http://127.0.0.1:8150/?revealAvatar=$id&bustCapture=$bg&bustGesture=$gesture" --out $out.export > $out.log 2>&1
  mv $out.export/frames $out && echo "$id $bg ok" || echo "$id $bg FAIL"
}
for c in $cast; do for bg in white black; do
  one $c $bg &
  while (( ${#jobstates} >= 4 )); do sleep 0.5; done
done; done
wait
echo DONE
