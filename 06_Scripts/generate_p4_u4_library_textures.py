"""Build the library trim atlas and its five CS2 maps. Run using py -B."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFont, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "04_ProjectFiles/XMULibrary"
SRC = ROOT / "03_Texture_Sources/P4_U4_Library"
for d in (OUT, SRC):
    d.mkdir(exist_ok=True, parents=True)
rng = np.random.default_rng(409154036)
base = np.full((2048,2048,4),255,np.uint8)
mask = np.zeros_like(base)
ctrl = np.zeros_like(base)
height = np.zeros((2048,2048),np.float32)
# row, column, sRGB, gloss, coat, metallic, snow removal, texture
def patch(row,col,c,g,k=0,m=0,snow=0,kind="",span=1):
    sl=np.s_[row*512:(row+1)*512,col*512:(col+span)*512]
    y,x=np.mgrid[:512,:512*span]
    n=rng.normal(size=x.shape)
    tint=n*3
    h=n*.055
    if kind in ("brick","stone","pale","floor","ashlar","sign"):
        w,d={"brick":(54,15),"stone":(96,48),"pale":(48,13),"floor":(64,64),
             "ashlar":(130,56),"sign":(82,22)}[kind]
        u=x+(y//d%2)*(w//2 if kind in ("brick","pale","sign") else 0)
        seam=(u%w<1)|(y%d<1)
        tint+=rng.normal(0,4,(48,32))[y//d,u//w]
        tint+=seam*({"brick":27,"pale":-20,"sign":-28}.get(kind,-40))
        h-=seam*.53
    if kind=="glass":
        tint=10*np.cos(x*.016-y*.022)+13*np.sin(y*.005)+n*.95
        div=(x%128<8)|(y%385<10)|(x<10)|(x>501)|(y>501)
        h+=div*.3
        tint[div]=-52
    if kind=="green":
        tint=10*np.sin(x*.22)+6*np.cos(y*.09)+n*15
        h=n*.19
    if kind=="tiles":
        rib=np.maximum(0,np.cos(x*np.pi/13))
        tint+=rib*23-(y%54<4)*29+np.sin(y*np.pi/27)*5
        h+=rib*3-(y%54<4)*.64
    base[sl][:,:,:3]=np.clip(np.array(c)+tint[...,None],0,255)
    mask[sl]=[m,k,0,g]
    ctrl[sl][:,:,3]=snow
    height[sl]=h

patch(0,0,(166,79,60),47,kind="brick")
patch(0,1,(219,210,195),58,kind="pale")
patch(0,2,(230,225,212),72)
patch(0,3,(125,127,131),65,kind="ashlar")
patch(1,0,(180,78,51),95,31,kind="tiles")
patch(1,1,(104,128,60),34,kind="green")
patch(1,2,(196,188,173),58,kind="floor")
patch(1,3,(215,207,191),56,kind="stone")
patch(2,0,(57,89,101),208,103,52,255,"glass")
patch(2,1,(36,44,48),153,10,136,255)
patch(2,2,(80,128,147),218,115,53,255,"glass")
patch(2,3,(205,194,168),66,0,0,255)
patch(3,0,(211,200,179),60,0,0,255,"sign",3)
patch(3,3,(72,85,87),180,51,73,0,"glass")
# Carved shadow, light bevel and metallic lettering. Separate geometry handles the archivolt.
a=Image.new("L",(1536,512)); draw=ImageDraw.Draw(a)
for text,size,font,y,pitch in [("图书馆",222,"simkai.ttf",153,340),("LIBRARY",119,"arialbd.ttf",378,149)]:
    typeface=ImageFont.truetype(str(Path("C:/Windows/Fonts")/font),size)
    for i,ch in enumerate(text):
        draw.text((768+(i-(len(text)-1)*.5)*pitch,y),ch,255,font=typeface,anchor="mm",stroke_width=3)
reg=np.s_[1536:,0:1536]
for dx,dy,c,z in [(9,10,[90,78,70],-.75),(-4,-3,[245,241,232],.45),(0,0,[44,63,72],.88)]:
    l=np.roll(np.asarray(a),(dy,dx),axis=(0,1))>90
    base[reg][l,:3]=c
    height[reg][l]=z
    mask[reg][l]=[160,30,0,163]
# Image Y increases down, so +V in the normal map points upwards.
relief=Image.fromarray(np.clip(88+height*36,0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(.82))
relief.save(SRC/'Relief.png')
dy,dx=np.gradient(np.asarray(relief,dtype='f')/36)
v=np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
normal=np.rint(127.5*(1+v/np.linalg.norm(v,axis=2,keepdims=True))).astype('uint8')
for key,data in dict(BaseColor=base,MaskMap=mask,ControlMask=ctrl,Normal=normal,Emissive=np.zeros_like(normal)).items():
    Image.fromarray(data).save(OUT/f"XMULibrary_{key}.png")
    data=np.asarray(Image.open(OUT/f"XMULibrary_{key}.png"))
    assert data.shape==(2048,2048,3 if key in ("Normal","Emissive") else 4)
    if key=="Emissive": assert data.max()==0
    if key=="MaskMap": assert data[:,:,2].max()==0
    if key=="ControlMask": assert data[:,:,:3].max()==0
    if key=="BaseColor": assert data[:,:,3].min()==255
print("5 x 2K / emis_max == 0 / mask_B_max == 0")
