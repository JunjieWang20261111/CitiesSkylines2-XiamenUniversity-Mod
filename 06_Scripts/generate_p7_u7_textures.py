"""U7 curtain wall atlas. Run with py -B before building in Blender."""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAME = 'XMUShimaoTwinTowers'
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '04_ProjectFiles' / NAME
SRC = ROOT / '03_Texture_Sources/P7_U7_Shimao'
for folder in OUT, SRC:
    folder.mkdir(parents=True, exist_ok=True)
S = 2048
rng = np.random.default_rng(709)
atlas = {}
base = np.full((S, S, 4), [42, 54, 66, 255], np.uint8)
height = np.zeros((S, S), 'f')
mask = np.full_like(base, [110, 156, 0, 224])
ctl = np.full_like(base, [0, 0, 0, 255])


def patch(name, rect, color, metal, coat, gloss, snow=255):
    x, y, w, h = rect
    atlas[name] = rect
    area = np.s_[y:y+h, x:x+w]
    base[area][..., :3] = color
    mask[area] = (metal, coat, 0, gloss)
    ctl[area][..., 3] = snow
    return base[area][..., :3], mask[area], height[area], np.indices((h, w))


# Each full tower side samples one rectangle, with 3 vision panes per bay.
# Deep reflective steel-slate curtain glass calibrated to match CS2's LOD0 _Gls shader so
# zooming out to LOD1/LOD2 (where _Gls drops out) produces ZERO bright baby-blue color shift!
glass, m, relief, (y, x) = patch('curtain', (16, 32, 960, 1984), (40, 54, 66), 118, 168, 234)
ix, iy = x // 20, y // 31
cx, cy = x % 20, y % 31
reflected = 7*np.sin(x/82+y/940) + 5*np.sin(x/136 - y/145) + 6*np.cos(x/530 + y/310)
shade = rng.normal(0, 4.0, (64, 48))[iy, ix] + rng.normal(0, 1.8, 48)[ix]
spandrel = (cy < 7) | (cy >= 29)
plant = np.isin(iy, [10, 26, 42, 58])
variation = (shade + reflected + 3 - 7*y/1984 - 12*spandrel + 4*np.sin(cy*.23)
             + np.where(plant, np.where(cx % 4 < 2, 22, -10), 0))
glass[:] = np.clip(glass + variation[..., None], 16, 165)
glass[cy == 0] = (62, 74, 84)
glass[cy == 7] = (28, 40, 50)
glass[cx == 1] = (26, 38, 48)
glass[cx == 0] = (122, 134, 144)
m[spandrel, 0] = 96
m[spandrel, 3] = 192
m[cx == 0, 0] = 165
m[cx == 0, 3] = 208
relief[spandrel] = .22
relief[(cx == 0) | (cy == 0)] = .75


def masonry(name, rect, color, cols, rows, shine, snow=0):
    rgb, _, h, (yy, xx) = patch(name, rect, color, 0, 0, shine, snow)
    hh, ww = yy.shape
    i, j = yy*rows//hh, xx*cols//ww
    seam = ((yy*rows % hh < rows) | (xx*cols % ww < cols))
    noise = rng.normal(0, 3.5, yy.shape) + rng.normal(0, 3.2, (rows, cols))[i, j]
    rgb[:] = np.clip(rgb + (noise - 34*seam)[..., None], 0, 255)
    h[:] = noise*.009 - seam*.35


masonry('paving', (1024, 16, 512, 512), (176, 178, 173), 16, 16, 55)
masonry('facade', (1552, 16, 480, 256), (226, 221, 209), 6, 5, 72, 255)
masonry('deck', (1552, 288, 480, 240), (153, 161, 164), 9, 6, 55)

for n, (label, rgb, metal, coat, gloss, snow) in enumerate([
    ('silver', (228, 234, 242), 135, 96, 212, 255),
    ('edge', (168, 186, 198), 115, 86, 194, 0),
    ('shadow', (52, 68, 80), 52, 65, 152, 255),
    ('white', (228, 224, 212), 0, 0, 72, 0),
    ('inlay', (95, 105, 115), 0, 0, 64, 0),
    ('brass', (176, 138, 65), 172, 75, 181, 255),
    ('leaf', (65, 90, 61), 0, 0, 35, 0),
    ('slate', (64, 88, 106), 46, 95, 168, 0),
]):
    rgbmap, _, h, (yy, xx) = patch(label, (1024+n*128, 544, 112, 112), rgb, metal, coat, gloss, snow)
    noise = rng.normal(0, 9 if label == 'leaf' else 1.5, h.shape)
    rgbmap[:] = np.clip(rgbmap + noise[..., None], 0, 255)
    h[:] = noise*.008

rgb, m, h, (yy, xx) = patch('shop', (1024, 672, 1008, 240), (44, 58, 70), 108, 158, 228)
rgb[:] = np.clip(rgb + (5*np.sin(xx/41) + 9*np.sin(yy/47))[..., None], 16, 180)
rgb[(yy % 120 < 5) | (xx % 84 < 4)] = (24, 34, 42)
bars = (xx % 84 < 2) | (yy % 120 < 2)
rgb[bars] = (144, 156, 166)
m[bars, 0] = 160
h[bars] = .8


def title(name, rect, text, font, bg, fg, metal):
    rgb, m, h, _ = patch(name, rect, bg, metal, 50 if metal else 0, 167 if metal else 72)
    w, v = rect[-2:]
    letters = Image.new('L', (w, v))
    d = ImageDraw.Draw(letters)
    ft = ImageFont.truetype('C:/Windows/Fonts/' + font, int(v*.69))
    l, t, r, b = d.textbbox((0, 0), text, font=ft)
    assert r-l < w-16
    d.text(((w-r-l)//2, (v-t-b)//2), text, fill=255, font=ft)
    a = np.asarray(letters, 'f')/255
    rgb[:] = rgb * (1 - .61*np.roll(a, (5, 4), (0, 1)))[..., None]
    rgb[:] = rgb*(1-a[..., None]) + a[..., None]*fg
    h[:] = a*1.7
    m[a > .3] = (170, 96, 0, 200)


title('mall', (1024, 928, 1008, 208), '世茂  |  Emall', 'msyhbd.ttc', (226, 221, 209), (147, 104, 36), 0)
title('shimao', (1024, 1152, 1008, 168), 'SHIMAO  世茂', 'msyhbd.ttc', (36, 48, 60), (236, 232, 216), 92)
title('hotel', (1024, 1336, 1008, 168), 'C O N R A D', 'arialbd.ttf', (36, 48, 60), (236, 228, 208), 92)
for i, (ink, accent) in enumerate([
    ((33, 83, 108), (207, 148, 95)), ((151, 62, 48), (236, 194, 139)),
    ((42, 73, 90), (115, 181, 172)), ((32, 50, 84), (200, 195, 164)),
]):
    rgb, m, h, (y, x) = patch('banner'+str(i), (1024+i*256, 1520, 240, 512), ink, 0, 26, 105)
    rgb[(x-125)**2 + (y-178+i*24)**2 < 81**2] = accent
    for k in range(7):
        rgb[y > 241+k*40+55*np.sin(x/83+i+k*.6)] = np.array(ink)*(1-k/9)+np.array(accent)*k/9
    rgb[16:24, 18:101] = accent
    rgb[32:35, 18:68] = accent
    h[:4] = .3

# Dilate atlas borders into the gutters to keep distant mip levels clean.
for x, y, w, h in atlas.values():
    for data in base, mask, height, ctl:
        data[y:y+h, x-8:x] = data[y:y+h, x:x+1]
        data[y:y+h, x+w:x+w+8] = data[y:y+h, x+w-1:x+w]
        data[y-8:y, x-8:x+w+8] = data[y:y+1, x-8:x+w+8]
        data[y+h:y+h+8, x-8:x+w+8] = data[y+h-1:y+h, x-8:x+w+8]
dy, dx = np.gradient(height)
normal = np.dstack((-dx, dy, np.ones_like(dx)))  # UV v runs opposite to the PNG row index
normal /= np.linalg.norm(normal, axis=2, keepdims=True)
normal = np.rint(127.5*(1+normal)).astype('uint8')
Image.fromarray(np.clip((height+1)*21000, 0, 65535).astype('uint16')).save(SRC/'Relief.png')
(SRC/'Atlas.json').write_text(json.dumps(atlas, indent=2), encoding='utf8')
for name, data in [('BaseColor', base), ('MaskMap', mask), ('Normal', normal),
                   ('ControlMask', ctl), ('Emissive', np.zeros_like(normal))]:
    p = OUT/f'{NAME}_{name}.png'
    Image.fromarray(data).save(p)
    check = np.asarray(Image.open(p))
    assert check.shape == data.shape and np.array_equal(check, data)
    if name == 'Emissive':
        print('emis_max =', check.max())
        assert check.max() == 0
    if name == 'MaskMap':
        print('mask_B_max =', check[..., 2].max())
        assert check[..., 2].max() == 0
assert base[..., 3].min() == 255 and ctl[..., :3].max() == 0

# Optional one-command rebuild, including the Cycles previews and repository validator.
if '--build' in sys.argv:
    subprocess.run(['E:/Blender/blender.exe', '-b', '-t', '4', '--factory-startup',
                    '--python-exit-code', '1', '-P', '06_Scripts/build_p7_u7_shimao.py'],
                   cwd=ROOT, check=True)
    subprocess.run([sys.executable, '-B', '06_Scripts/pack_cs2_textures.py', '--validate',
                    '--name', NAME, '--dir', str(OUT)], cwd=ROOT, check=True)
