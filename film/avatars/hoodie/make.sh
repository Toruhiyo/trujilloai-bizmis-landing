set -e
.venv/bin/python build.py; .venv/bin/python pack.py
npx -y @gltf-transform/cli@4.1.1 prune hoodie-new-raw.glb t.glb --keep-attributes true >/dev/null 2>&1; npx -y @gltf-transform/cli@4.1.1 meshopt t.glb hoodie-new.glb --level high --quantize-position 16 --quantize-normal 12 2>&1 | tail -1
cp hoodie-new.glb ~/Projects/Bizmis/trujilloai-bizmis-landing-wt-ad1-gen2/public/promo/avatars/hoodie.glb
