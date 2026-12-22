import math, sys
from PIL import Image, ImageDraw
N = 1024; im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((100, 100, 924, 924), 186, fill='#c8283c'); d.ellipse((190, 190, 834, 834), fill='#ffffff'); d.ellipse((226, 226, 798, 798), fill='#2a93e8')
for a in range(4): # crosshair
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][a]; p, q = (512 + c * 110, 512 + s * 110), (512 + c * 236, 512 + s * 236); d.line((*p, *q), fill='#ffffff', width=54)
d.polygon([(512 + math.cos(i * math.pi / 5 - math.pi / 2) * (92 if i % 2 == 0 else 40), 512 + math.sin(i * math.pi / 5 - math.pi / 2) * (92 if i % 2 == 0 else 40)) for i in range(10)], fill='#ffd34d')
im.save(sys.argv[1]); im.save(sys.argv[1].replace('.icns', '.png'))
