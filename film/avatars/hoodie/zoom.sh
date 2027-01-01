/Applications/Blender.app/Contents/MacOS/Blender -b -P zoom.py -- now-hood.ply,new-hood.ply,new-cords.ply,skin.ply,skinneck.ply $PWD/z_ >/tmp/z.log 2>&1 || tail -5 /tmp/z.log
.venv/bin/python -c "
from PIL import Image
s=Image.new('RGB',(1800,1600)); [s.paste(Image.open(f'z_{i}.png').convert('RGB'),((i%2)*900,(i//2)*800)) for i in range(4)]; s.save('zoom.png')"
