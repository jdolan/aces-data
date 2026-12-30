"""pairs.py OUT "label|name/shot" ...: each row before on the left and after on the right, the console lines cropped."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, rows = sys.argv[1], [a.split('|') for a in sys.argv[2:]]
W, H, TOP = 960, 540, 90
font = ImageFont.load_default(size=26)
sheet = Image.new('RGB', (W * 2 + 8, H * len(rows) + 8 * (len(rows) - 1)), (255, 255, 255))
for i, (label, path) in enumerate(rows):
    run, shot = path.split('/')
    for j, k in enumerate(('before', 'after')):
        im = Image.open(f'out-{run}-{k}/{shot}.png').convert('RGB')
        im = im.crop((0, TOP, im.width, im.height)).resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        text = f'{label}: {k}'
        box = d.textbbox((14, H - 42), text, font=font)
        d.rectangle((box[0] - 8, box[1] - 6, box[2] + 8, box[3] + 6), fill=(0, 0, 0))
        d.text((14, H - 42), text, fill=(255, 230, 80), font=font)
        sheet.paste(im, (j * (W + 8), i * (H + 8)))
sheet.save(out, quality=90)
