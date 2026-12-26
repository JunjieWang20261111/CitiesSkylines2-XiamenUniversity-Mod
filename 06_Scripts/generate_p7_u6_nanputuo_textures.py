"""Generate Nanputuo Temple's two CS2 material sets and their common UV dictionary."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'03_Texture_Sources/P7_U6_Nanputuo'
SRC.mkdir(exist_ok=True,parents=True)
rng=np.random.default_rng(164548741)
size=2048
atlas=np.full((size,size,4),255,'uint8')
mask=np.zeros_like(atlas)
ctrl=np.zeros_like(atlas)
height=np.zeros((size,size),'float32')
uv={}
names=['jade','smoke','red','celadon',
       'stone','carved','paving','slate',
       'beam','column','gold','trim',
       'window','door','fret','niche',
       'npt','tw','dx','db',
       'ft','st','ws','ct',
       'brick','ivory','coral','deep']
# Four 512 square roofing swatches, followed by six rows of trim.
pal={
 'jade':((47,125,96),150,120,0), 'smoke':((79,105,100),148,120,0),
 'red':((181,81,53),97,32,0), 'celadon':((45,120,92),154,145,0),
 'stone':((219,210,196),58,0,0),'carved':((232,225,213),72,0,0),
 'paving':((183,175,165),60,0,0),'slate':((26,76,78),246,248,255),
 'beam':((132,40,35),88,20,255),'column':((159,37,32),96,28,255),
 'gold':((231,175,77),170,90,0),'trim':((33,100,127),150,120,0),
 'window':((53,54,56),145,55,255),'door':((103,32,29),85,19,255),
 'fret':((37,80,68),111,87,255),'niche':((150,146,133),50,0,255),
 'brick':((164,81,61),47,0,0),'ivory':((223,215,201),63,0,255),
 'coral':((184,69,43),148,120,0),'deep':((82,37,28),88,20,255)
}
signs=dict(npt='陀普南',tw='殿王天',dx='殿寶雄大',db='殿悲大',ft='堂法',st='閣經藏',ws='塔壽萬',ct='堂禪')
for i,key in enumerate(names):
    w,h=512,512 if i<4 else 256
    x0=i%4*w
    y0=0 if i<4 else (1+i//4)*256
    area=np.s_[y0:y0+h,x0:x0+w]
    uv[key]=[(x0+5)/size,1-(y0+h-5)/size,(x0+w-5)/size,1-(y0+5)/size]
    base,gloss,coat,snow=pal.get(key,((38,28,29),84,25,255))
    y,x=np.mgrid[:h,:w]
    rgb=np.full((h,w,3),base,dtype=float)
    relief=rng.normal(0,.028,(h,w))
    mask[area]=[185 if key=='gold' else (18 if key=='slate' else 0),coat,0,gloss]
    ctrl[area][...,3]=snow
    if i<4:
        rib=(1+np.cos(x*np.pi/(4 if key!='celadon' else 3)))/2
        if key in ('jade','smoke'):
            rgb[rib<.4]=(145,84,54) if key=='jade' else (94,79,63)
        seam=(y%18)
        relief+=rib*2.8+seam/21
        rgb*= (.82+rib*.25+seam*.005-(seam<2)*.23)[...,None]
    if key in ('paving','stone','brick'):
        a,b={'paving':(14,11),'brick':(36,16),'stone':(112,48)}[key]
        u=(x+(y//b%2)*(a//2))
        mortar=(u%a<1)|(y%b<1)
        rgb+=rng.normal(0,4,(h//b+1,w//a+2))[y//b,u//a,None]
        rgb[mortar]=(196,188,174) if key=='brick' else rgb[mortar]*(.82 if key=='paving' else .62)
        relief[mortar]-=.8
    if key=='slate':
        # Serene Fangsheng Pond PBR specular water (replaces unsupported _Wtr submesh!).
        u_r=x*(2*np.pi/w)
        v_r=y*(2*np.pi/h)
        rip=(.42*np.sin(u_r*12+v_r*5)+.28*np.sin(u_r*23-v_r*11)+.18*np.cos(u_r*37+v_r*19))
        grad=np.sin(u_r*2+v_r)*5+np.cos(u_r*3-v_r*2)*4
        rgb[:,:,0]+=grad*.5+rip*5.0
        rgb[:,:,1]+=grad*.9+rip*8.5
        rgb[:,:,2]+=grad*1.0+rip*9.5
        relief+=rip*.55
    if key in ('column','beam','deep'):
        rgb+=np.sin(x*.5+np.sin(y/50))[...,None]*3.5
    im=Image.fromarray(np.clip(rgb,0,255).astype('uint8'))
    d=ImageDraw.Draw(im)
    amber=(231,181,81)
    ivory=(228,219,201)
    if key in signs:
        d.rectangle((9,10,502,245),outline=amber,width=5)
        word=signs[key]
        font=ImageFont.truetype('C:/Windows/Fonts/simkai.ttf',min(171,458//len(word)))
        for delta,col in [(4,(10,10,12)),(0,(250,197,91))]:
            d.text((256+delta,126+delta),word,fill=col,font=font,anchor='mm')
    if key=='fret':
        for j in range(0,513,64):
            d.rectangle((j-4,0,j+4,255),fill=(149,46,35))
            for top in (6,177):
                d.rectangle((j+7,top,j+56,top+67),outline=amber,width=5)
        for j in (84,164):
            d.rectangle((0,j-7,511,j+7),fill=(158,48,32))
            d.line((0,j,511,j),fill=amber,width=3)
    if key=='trim':
        for off,c in [(7,amber),(20,(177,46,32)),(35,ivory),(46,(26,53,73))]:
            for j in (off,h-off):
                d.line((0,j,512,j),fill=c,width=10)
        for k in range(-64,560,128):
            for dx,dy in [(0,32),(0,-32),(32,0),(-32,0)]:
                d.ellipse((k+dx-26,102+dy,k+dx+26,154+dy),fill=(180,51,38),outline=ivory,width=5)
            d.ellipse((k-19,109,k+19,147),fill=amber)
            d.polygon([(k+39,128),(k+64,79),(k+89,128),(k+64,177)],fill=amber)
    if key in ('window','door'):
        for p in range(0,512,64):
            d.rectangle((p,0,p+10,h),fill=(148,74,46))
            if key=='door':
                for q in range(25,250,44):
                    d.ellipse((p+30,q,p+41,q+10),fill=amber)
        for q in (6,48,128,206,247):
            d.rectangle((0,q-5,512,q+5),fill=(146,77,46))
        d.rectangle((7,7,504,248),outline=amber,width=5)
    if key=='niche':
        # Recessed carved stone relief on each octagonal pagoda base.
        d.rectangle((0,0,511,255),fill=ivory)
        d.rounded_rectangle((50,8,462,274),radius=138,fill=(102,96,86),outline=(190,184,171),width=9)
        d.ellipse((175,29,337,116),fill=(170,160,139))
        d.ellipse((222,36,290,79),fill=ivory)
        d.ellipse((208,48,304,101),fill=ivory)
        d.rounded_rectangle((139,102,373,199),radius=65,fill=ivory)
        for a in range(4):
            d.arc((158+a*12,86+a*7,357-a*12,168+a*7),0,170,fill=(144,135,123),width=4)
        d.ellipse((103,167,409,221),fill=ivory,outline=(159,151,137),width=5)
        d.rounded_rectangle((81,217,431,240),radius=10,fill=ivory)
    pix=np.array(im,dtype=float)
    if key in signs or key in ('trim','fret','niche','window','door'):
        relief+=pix.mean(axis=2)/85
        if key in signs:
            mask[area][pix[:,:,0]>175]=[165,80,0,160]
    atlas[area][:,:,:3]=np.clip(pix+rng.normal(0,3,(h,w,1)),0,255).astype('uint8')
    height[area]=relief
# Image rows run downwards, the tangent-space Y axis points upwards.
dy,dx=np.gradient(height)
normal=np.stack((-dx,dy,np.ones_like(dx)),axis=-1)
normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
normal=np.rint(127.5*(normal+1)).astype('uint8')
assert not mask[:,:,2].any() and not ctrl[:,:,:3].any()
(SRC/'regions.json').write_text(json.dumps(uv,indent=2),encoding='utf8')
Image.fromarray(np.clip((height+2)*37,0,255).astype('uint8')).save(SRC/'Height.png')
maps=dict(BaseColor=Image.fromarray(atlas),Normal=Image.fromarray(normal),MaskMap=Image.fromarray(mask),
          Emissive=Image.new('RGB',(size,size)),ControlMask=Image.fromarray(ctrl))
for name in ('XMUNanputuoTemple','XMUNanputuoPagodas'):
    out=ROOT/'04_ProjectFiles'/name
    out.mkdir(parents=True,exist_ok=True)
    for suffix,im in maps.items():
        im.save(out/f'{name}_{suffix}.png')
    shares={f'{name}_LOD{lod}_{s}.png':f'{name}_{s}.png' for lod in (1,2) for s in maps}
    (out/'settings.json').write_text(json.dumps(dict(sharedAssets=shares),indent=2),encoding='utf8')
    assert Image.open(out/f'{name}_Emissive.png').getbbox() is None
    print(name,'emis_max=0 mask_B_max=0')
