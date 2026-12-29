"""
Draws the Interactive PCB BOM logo and writes every size the project uses.

Run from the repo root:   python assets/make_logo.py

The design: a circuit board (left) and a BOM list (right), with one part
on the board and its row in the list highlighted in the same orange --
the add-in's core idea, "click a row, see the part". Drawn at 1024 px and
scaled down, so every size comes from one master and they always match.

Outputs:
  assets/logo-1024.png, assets/logo-120.png        master + App Store icon
  PcbIbomExport/Resources/PcbIbomExport/            Fusion toolbar icons:
      16x16.png, 32x32.png, 64x64.png               standard
      16x16@2x.png, 32x32@2x.png                    high-DPI screens
"""
import os
from PIL import Image, ImageDraw
S = 1024
BG, BOARD, EDGE, PAD, LIST, HI = (31, 42, 51, 255), (30, 110, 60, 255), (70, 160, 95, 255), (214, 170, 60, 255), (226, 233, 240, 255), (255, 122, 0, 255)
img = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
d.rounded_rectangle([24, 24, S-24, S-24], radius=200, fill=BG)                      # tile
d.rounded_rectangle([110, 190, 590, 834], radius=60, fill=BOARD, outline=EDGE, width=22)  # board
def part(x, y, w, h, hi=False):                                                        # a 2-pad part
    if hi: d.rounded_rectangle([x-34, y-34, x+w+34, y+h+34], radius=36, outline=HI, width=30)
    d.rectangle([x, y, x+w*0.36, y+h], fill=HI if hi else PAD)
    d.rectangle([x+w*0.64, y, x+w, y+h], fill=HI if hi else PAD)
part(195, 280, 150, 80); part(395, 280, 120, 70); part(205, 610, 120, 70); part(360, 560, 150, 110, hi=True)
d.line([(345, 320), (395, 315)], fill=PAD, width=18); d.line([(270, 360), (270, 610)], fill=PAD, width=18)
for i, y in enumerate([250, 410, 570, 730]):                                           # BOM rows
    hi = (i == 2)
    d.rounded_rectangle([650, y, 920, y+90], radius=26, fill=HI if hi else LIST)

here = os.path.dirname(os.path.abspath(__file__))
res = os.path.join(here, '..', 'PcbIbomExport', 'Resources', 'PcbIbomExport')
img.save(os.path.join(here, 'logo-1024.png'))
img.resize((120, 120), Image.LANCZOS).save(os.path.join(here, 'logo-120.png'))
for name, size in (('16x16', 16), ('32x32', 32), ('64x64', 64), ('16x16@2x', 32), ('32x32@2x', 64)):
    img.resize((size, size), Image.LANCZOS).save(os.path.join(res, f'{name}.png'))
print('logo written')
