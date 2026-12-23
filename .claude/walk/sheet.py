"""sheet.py <out.png> <picture.png>...: the pictures side by side, 330 pixels wide each.

Run with: uv run --no-project --with pillow python sheet.py ..."""

import sys

from PIL import Image

pictures = [Image.open(path).convert("RGB") for path in sys.argv[2:]]
pictures = [p.resize((330, int(p.height * 330 / p.width))) for p in pictures]
width = sum(p.width for p in pictures) + 8 * (len(pictures) - 1)
out = Image.new("RGB", (width, max(p.height for p in pictures)), "gray")
x = 0
for picture in pictures:
    out.paste(picture, (x, 0))
    x += picture.width + 8
out.save(sys.argv[1])
