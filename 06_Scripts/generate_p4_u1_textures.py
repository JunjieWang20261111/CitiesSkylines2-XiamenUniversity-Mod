"""Build U1 granite, stone relief and sign atlas. py -B 06_Scripts/generate_p4_u1_textures.py"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "03_Texture_Sources/P4_U1_Gates"
NAME = "XMUGatesUpgrade"
OUT = ROOT / "04_ProjectFiles" / NAME
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1921)
color = np.full((2048,2048,4),255,np.uint8)
mask = np.zeros_like(color)
control = np.zeros_like(color)
height = np.zeros((2048,2048),np.float32)
# sRGB, metallic / coat / gloss / snow remove, stone bond columns / rows
# Unified warm pale sandstone-granite family for Xicun piers (0) & swept lintel (4) so no dark-brown vs cool-grey clash!
stone = [
    ((198,191,180),0,0,63,0,4,8), ((202,161,145),0,0,59,0,4,8),
    ((230,225,212),0,0,73,0,0,0), ((224,219,207),0,0,71,0,3,6),
    ((204,192,176),0,0,59,0,4,7), ((101,95,81),90,28,137,255,0,0),
    ((154,150,142),0,0,76,255,0,0), ((56,78,101),121,89,145,255,0,0),
    ((216,211,197),0,0,52,0,8,8), ((214,208,191),0,0,60,0,3,5),
    ((194,187,176),0,0,67,0,0,0), ((208,199,184),42,20,115,0,6,4)
]
for i,(rgb,metal,coat,gloss,snow,nx,ny) in enumerate(stone):
    y,x = np.mgrid[:512,:512]
    reg = np.s_[i//4*512:i//4*512+512,i%4*512:i%4*512+512]
    grit = rng.normal(0,7,x.shape)
    shade = grit + gaussian_filter(grit,1.8)*2.8 + gaussian_filter(grit,21)*23
    field = grit*.013
    if nx:
        u,v = x/(512/nx),y/(512/ny)
        u = u+.5*(np.floor(v)%2 if i!=8 else 0)
        joint = np.minimum(np.abs(u-np.rint(u))*512/nx, np.abs(v-np.rint(v))*512/ny)
        groove = np.clip(2-joint,0,1)
        shade += rng.normal(0,3,(ny,nx+1))[v.astype(int),u.astype(int)]
        shade -= groove*(93 if i==3 else 56)
        field -= groove*1.55
    color[reg][:,:,:3] = np.clip(np.array(rgb)+shade[:,:,None],0,255)
    mask[reg] = metal,coat,0,gloss
    control[reg][:,:,3] = snow
    height[reg] = field

for i,(name,bg,ink) in enumerate([("Danan",1,(243,192,86)),("Xicun",4,(238,182,58)),
                                  ("Danan",3,(83,83,76)),("Danan",3,(203,174,108))]):
    y0,x0 = 1536+i//2*256,i%2*1024
    reg = np.s_[y0:y0+256,x0:x0+1024]
    bgreg = np.s_[bg//4*512+125:bg//4*512+381,bg%4*512:bg%4*512+512]
    for a in [color,mask,height]:
        a[reg] = np.concatenate([a[bgreg]]*2,1)
    im = Image.open(SRC/(name+"Lettering.pbm")).convert("L")
    im.thumbnail((941,181))
    w,h = im.size
    # Bicubic reconstruction at the allocated atlas scale.
    w,h = min(942,round(w*181/h)),181
    letters = np.zeros((256,1024),bool)
    letters[37:218,512-w//2:512-w//2+w] = np.array(im.resize((w,h),Image.Resampling.BICUBIC))>127
    d = distance_transform_edt(letters)-distance_transform_edt(~letters)
    shadow = gaussian_filter(np.roll((d>-3)*1.,(6,5),(0,1)),2)
    color[reg][:,:,:3] = color[reg][:,:,:3]*(1-.76*shadow[:,:,None])
    color[reg][letters,:3] = ink
    mask[reg][letters] = 145,70,0,178
    height[reg][:] += np.clip((d+1)*.9,0,4)
    control[reg][:,:,3] = 255

dy,dx = np.gradient(gaussian_filter(height,.84))
normal = np.stack([-dx,dy,np.ones_like(dx)],2)
normal /= np.linalg.norm(normal,axis=2,keepdims=True)
normal = np.rint(127.5*(normal+1)).astype(np.uint8)
emis = np.zeros_like(normal)
for key,a in dict(BaseColor=color,MaskMap=mask,ControlMask=control,Normal=normal,Emissive=emis).items():
    path = OUT/f"{NAME}_{key}.png"
    Image.fromarray(a).save(path,compress_level=6)
    assert np.array_equal(a,np.asarray(Image.open(path)))
assert color[:,:,3].min()==255 and emis.max()==mask[:,:,2].max()==control[:,:,:3].max()==0
print("2K x 5, emis_max == mask_B_max == 0")
