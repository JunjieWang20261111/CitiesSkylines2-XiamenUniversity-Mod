from calibrate import *
from shapely.geometry import box as rect, MultiPolygon
from shapely.ops import unary_union
from xml.sax.saxutils import escape
import random
random.seed(9)
out=[]
add=out.append
def g(name,label,extra=''):
 add(f'<g id="{name}" inkscape:groupmode="layer" inkscape:label="{label}" {extra}>')
def end():add('</g>')
def fmt(x):return str(round(float(x),2)).removesuffix('.0')
def d(points,closed=False):return 'M'+' '.join(fmt(x)+','+fmt(y) for x,y in points)+('Z' if closed else '')
def path(data,style='',key=''):
 add(f'<path '+(f'id="{key}" ' if key else '')+f'd="{data}" {style}/>')
def tag(x,y,s,size=17,color='#233e40',weight=600,anchor='middle',extra=''):
 add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>{escape(s)}</text>')
def poly(i):return Polygon(coords(str(i))).buffer(0)
def lines(i):return LineString(coords(str(i)))
def outline(poly):
 if poly.is_empty:return ''
 if hasattr(poly,'geoms'):return ''.join(outline(v) for v in poly.geoms)
 return d(poly.exterior.coords,True)+''.join(d(h.coords,True) for h in poly.interiors)
def shape(i,style='',prefix='w'):path(d(coords(str(i)),True),style,prefix+str(i))
def circle(x,y,r,style=''):add(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" {style}/>')
def block(x,y,w,h,fill,r=0,extra=''):add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>')
camp=poly(154986493)
frame=rect(-115,390,1575,1750)
buildings={int(i):poly(i) for i,(ids,t) in ways.items() if ('building' in t or i in ('151338227','151338237')) and len(ids)>3 and (camp.buffer(12).contains(poly(i).centroid) or i=="1213243560") and i!='1362798450'}
# Split only at corridor junctions on the saved OSM outlines. The vertex
# indices refer to map.osm and must be reviewed if the source geometry changes.
def split_group(source,parts):
 original=buildings.pop(source)
 vertices=coords(str(source))
 wings={}
 for key,indices in parts.items():
  wing=Polygon([vertices[j] for j in indices])
  assert wing.is_valid and original.covers(wing)
  wings[key]=wing
 links=original.difference(unary_union(list(wings.values())))
 assert len(links.geoms)==len(parts)-1
 buildings.update(wings)
 return sorted(links.geoms,key=lambda pg:pg.centroid.x if source==156122784 else pg.centroid.y)

qx_links=split_group(156122784,{
 'tongan':[10,11,12,13,14,15],
 'qunxian':[5,6,7,8,*range(17,29)],
 'jimei':[0,1,2,3,30,31]})
jg_links=split_group(156122776,{
 'baoxinliying':[6,7,8,9,10,11],
 'chengfeng':[2,3,4,5,12,13,14,15],
 'songen':[0,1,18,19]})
# Remaining links are shown schematically on the university plan.
def connector(start,finish):
 return LineString([start,finish]).buffer(1.8,cap_style='flat')
qx_links=[connector((229,1023),(250,1033)),*qx_links,connector((439,1121),(457,1130))]
jg_links.append(connector((522,1077),(510,1107)))
groups={
 'qunxian':('群贤楼群',[(156122793,'囊萤楼'),('tongan','同安楼'),('qunxian','群贤楼'),('jimei','集美楼'),(156122775,'映雪楼')],qx_links),
 'jiageng':('嘉庚楼群',[('baoxinliying','保欣丽英楼'),('chengfeng','成枫楼'),('songen','颂恩楼'),(156122783,'祖营楼'),(156122773,'钟铭选楼')],jg_links),
 # These two sets already have individual footprints in map.osm. The
 # middle and south rows of Nanqiang have no verified building numbers.
 'nanqiang':('南强楼群',[(1345636219,'庄汉水楼'),(1345636218,'南强·中排'),(1345636217,'南强·南排')],
             [connector((460,948),(460.5,963))]),
 'guoguang':('国光楼群',[(459839527,'国光一号楼'),(459839526,'国光二号楼'),(459839525,'国光三号楼')],[])}
primary_keys={'qunxian','songen',1345636219}
def building_number(group,j):
 if group=='jiageng':return '嘉庚'+'一二三四五'[j-1]
 if group=='nanqiang' and j==1:return '南强二'
 return ''
group_keys={key for _,wings,_ in groups.values() for key,_ in wings}
# Road classes, in increasing visual priority
roads={k:{} for k in ['outer','path','road','main','tunnel']}
for i,(ids,t) in ways.items():
 h=t.get('highway')
 if not h:continue
 k=int(i)
 if k in [167145464,436816941,551716657,551716658,551716659,151338205,472081158,437444555,911425800,551716656,183328694,106280904,127162345,1329802045,1329802046,1080160246,911417983,72233670,472075000,183694664,183695165,183695166,1551188281,1551188286,177861871,1551188288,1551188283,152446094,152446096,1551188289,166294755,177433002,129281220,152570661]:kind='outer'
 elif k==151338217:kind='tunnel'
 elif k in (167145465,151338223,151338239,151338226,152570665,152570675,152570698,152570699,155906971,152570695,151338238,151338211,151338214):kind='main'
 elif k in (152570609,152570612,152570614,152570657,152570693):kind='path'
 elif k in (1240889779,127162425) or (camp.intersects(lines(i)) and k not in (152446095,152446097,1213243557,552775548,911425802,911425803,911425804,1213243559,479223460,479223462,231879439,1319649931,300926349,301006862,301006860)):
  kind='path' if h in ('footway','steps','path') else 'road'
 else:continue
 line=lines(i).intersection(frame)
 if line.geom_type=='MultiLineString':line=max(line.geoms,key=lambda z:z.length)
 if not line.is_empty:roads[kind][i]=list(line.coords)


# Compared visually against the university plan, not surveyed
def newroad(kind,key,pts):roads[kind][key]=pts
newroad('road','south',[(247,1296),(238,1314),(232,1335)])
newroad('road','west',[(83,1203),(71,1233)])
newroad('road','lake',[(613,985),(666,985),(701,1003),(742,1007),(827,1012)])
newroad('road','westloop',[(193,937),(211,988),(252,997)])
newroad('road','northern',[(665,630),(678,596),(697,576),(698,552)])
newroad('road','lingyun',[(887,704),(906,747),(926,754),(929,773),(957,771),(1019,752)])
newroad('road','shijing',[(1108,1215),(1114,1251),(1189,1242),(1205,1267),(1208,1319),(1199,1395),(1164,1436),(1149,1441)])
newroad('road','furong',[(987,1320),(1032,1301),(1165,1283),(1163,1245)])
newroad('road','baicheng',[(1026,1409),(927,1424),(858,1431),(816,1439),(807,1447)])
newroad('path','hall',[(626,1357),(636,1330),(637,1302)])
newroad('path','yanwu',[(247,1296),(316,1333),(348,1339)])
newroad('path','southwest',[(117,1150),(139,1139),(188,1159)])
newroad('path','seaside',[(735,1399),(746,1436),(732,1476)])
newroad('path','gongyu',[(1149,1441),(1152,1452)])
newroad('road','jingxian',[(887,704),(882,745),(871,788),(864,838),(858,863),(836,873),(821,934)])
newroad('road','fengting',[(791,802),(834,818),(866,826)])
newroad('road','qinye',[(871,788),(886,789),(923,783),(946,790),(989,819)])


newroad('path','north-link',[(882,745),(819,724),(810,733)])
newroad('path','west-link',[(247,1296),(178,1264),(100,1217),(83,1203)])

print({k:len(v) for k,v in roads.items()},len(buildings))
# Base
add('''<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="-85 405 1610 1365" width="1932" height="1638" id="campus" font-family="Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif" stroke-linejoin="round" stroke-linecap="round">
<title>厦门大学 · 思明校区平面图</title>
<desc>上北下南，地图单位为米。主校园示意，地理数据 © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright</desc>
<defs>
<pattern id="wood" width="44" height="39" patternUnits="userSpaceOnUse"><path d="M6 11l3 -4 3 4M29 28l3 -4 3 4" fill="none" stroke="#87aa90" stroke-width="1.2" opacity=".42"/></pattern>
<pattern id="sea" width="60" height="26" patternUnits="userSpaceOnUse"><path d="M0 4q5 4 10 0t10 0m11 13q5 4 10 0t10 0" fill="none" stroke="#fff" opacity=".5" stroke-width="1.6"/></pattern>
<clipPath id="mapcut"><rect x="-85" y="405" width="1610" height="1260"/></clipPath>
</defs>''')
g('geography','地图主体','clip-path="url(#mapcut)"')
g('terrain','地表与海岸')
block(-85,405,1610,1260,'#f7f5ed')
mountain='M285 405H1525V1520Q1430 1510 1350 1464T1135 1420L956 1180 760 850 515 707Q419 623 285 405Z'
path(mountain,'fill="#e8efdf"')
hill='M760 390H1550V1418Q1350 1398 1149 1340L1095 1120 830 1024 717 686Z'
path(hill,'fill="#d8e8d3"')
path(hill,'fill="url(#wood)"')
for i in (1329803865,1351096084,151181439):
 shape(i,'fill="#efece1" stroke="#e3ded2" stroke-width="1.3"')
coast=lines(334467977).intersection(rect(-105,1200,1330,1900))
sea=d(coast.coords)+' V1980H-105Z'
for i in (164688341,164688343):shape(i,'fill="#f1e1bf"')
path(sea,'fill="#aed7dd" stroke="#8dc3cd" stroke-width="2"')
path(sea,'fill="url(#sea)"')
shape(154986493,'fill="#f2f1df" stroke="#669187" stroke-width="2.5" stroke-dasharray="7 5"')
end()
g('plants','绿地与林荫')
for i,(ids,t) in ways.items():
 if t.get('landuse')=='forest' or i=='301007741':shape(i,'fill="#c9e1bc"')
for pp in ['M366 1326L444 1210 485 1228 451 1268Z','M345 1108L485 1177 477 1185 341 1119Z','M425 1300L490 1256 518 1261 564 1280 473 1305Z','M805 944L823 959 813 996 730 989 742 944Z','M872 1030L944 1060 941 1076 920 1082Z','M586 839L653 866 626 922 560 892Z','M555 900L614 927 600 955 542 926Z','M222 1034L321 1086 316 1099 204 1046Z','M699 1281L936 1262 934 1290 730 1327Z','M1099 1008L982 1023 1002 1005 1101 988Z','M662 675L719 702 710 715 646 688Z']:
 path(pp,'fill="#c7dfb7"')
trees=[]
for name in ['155906971','152570675','152570698','152570699','151338226','167145465','127162425','152570695','164548748','424922844','156412906','1240889779','lake']:
 pts=next(v[name] for v in roads.values() if name in v)
 line=LineString(pts)
 for shift in [-1,1]:
  for u in range(8,int(line.length)-5,15):
   x,y=line.interpolate(u).coords[0]
   x1,y1=line.interpolate(u+1).coords[0]
   trees.append((x-10*shift*(y1-y),y+10*shift*(x1-x),random.uniform(3.1,4.9)))
for x,y,r0 in trees:
 circle(x,y,r0,'fill="'+random.choice(['#abcda6','#b4cfa3','#a2c7a3'])+'"')
end()
g('water','水域')
for i in [152570681,177695044,155906958,156166000,164548741]:
 shape(i,'fill="#9cd4de" stroke="#63acbb" stroke-width="1.6"')
shape(177695045,'fill="#b1ce99"')
end()
g('sports','运动场与球场')
for i,track,edge,lane in [(1485932617,'#d89178','#c67b61','#ffe0ca'),
                         (1485989278,'#4289c9','#286ba8','#d9f1ff')]:
 shape(i,f'fill="{track}" stroke="{edge}"')
 for delta in (2,4,6):path(outline(poly(i).buffer(-delta)),f'stroke="{lane}" stroke-width=".65" fill="none"')
for i in (1485932618,1485989279,152570610):shape(i,'fill="#86bd95"')
for i in [1485932619,1485989280,*range(1116456166,1116456185)]:
 shape(i,'fill="#8bc69e" stroke="#fffdf3" stroke-width=".8"')
 pts=coords(str(i))
 ar=np.array(list(poly(i).minimum_rotated_rectangle.exterior.coords)[:4])
 if np.linalg.norm(ar[1]-ar[0])<np.linalg.norm(ar[2]-ar[1]):ar=np.roll(ar,-1,axis=0)
 def rel(u,v):return ar[0]+u*(ar[1]-ar[0])+v*(ar[3]-ar[0])
 path(d([rel(.5,0),rel(.5,1)]),'stroke="#fffdf3" fill="none" stroke-width=".7"')
 circle(*rel(.5,.5),9 if i>1200000000 else 2.2,'stroke="#fffdf3" fill="none" stroke-width=".7"')
 if i>1200000000:
  for s in (0,1):path(d([rel(s,.2),rel(abs(s-.15),.2),rel(abs(s-.15),.8),rel(s,.8)]),'stroke="#fffdf3" fill="none" stroke-width=".75"')
add('<g transform="translate(893 1043) rotate(-11)" fill="none" stroke="#fffef5" stroke-width=".85">')
for x,y in [(x,y) for x in (0,18) for y in (0,36,72)]+[(x,y) for x in (41,59) for y in (50,80)]:
 add(f'<path d="M{x} {y}h15v26h-15ZM{x} {y+13}h15"/>')
end()
end()
g('routes','道路和步道','fill="none"')
for kind,width,edge in [('outer',9,'#d9d6cb'),('path',3.3,'#d0d2bf'),('road',6.5,'#cbcbb6'),('main',10,'#c9c5ac'),('tunnel',6,'#718b7c')]:
 g(kind,dict(outer='外围道路',path='步行路径',road='校内支路',main='主要道路',tunnel='隧道')[kind])
 for layer in (0,1):
  if kind=='tunnel' and layer==1:continue
  sw=width if layer else width+(1.6 if kind=='path' else 2.4)
  fill=('#fffefa' if kind!='outer' else '#fffef9') if layer else edge
  add(f'<g stroke="{fill}" stroke-width="{sw}">')
  for key,pts in roads[kind].items():
   path(d(pts),'stroke-dasharray="10 10"' if kind=='tunnel' else '',('line-' if layer else 'edge-')+key)
  end()
 end()
end()
g('plazas','广场与雕像')
path('M621 980L643 990Q651 1012 616 1051L589 1038Z','fill="#ebdfc6" stroke="#fffdf0" stroke-width="2"')
for x,y,r0 in [(780,1113,12),(508,1223,9),(332,1100,6),(823,1221,9)]:
 circle(x,y,r0,'fill="#efdfbf" stroke="#fffdf3" stroke-width="2"')
 circle(x,y,r0*.5,'fill="#d0bf96"')
end()
g('built','建筑轮廓')
featured=[560033573,409154036,154987231,560033572,560033574,560033570]
for i,pg in buildings.items():
 if i in group_keys:continue
 col='#ca7257' if i in featured else ('#e9af8d' if pg.area>1200 else '#eac09e')
 path(outline(pg),f'fill="{col}" stroke="#a9684e" stroke-width="1.1"',f'b-{i}')
for group,(title,wings,links) in groups.items():
 g('group-'+group,title)
 if links:
  g('links-'+group,title+'连廊','fill="#f2d6b4" stroke="#aa7959" stroke-width=".75"')
  for j,link in enumerate(links,1):path(outline(link),key=f'link-{group}-{j}')
  end()
 for j,(key,name) in enumerate(wings,1):
  col='#c6674b' if key in primary_keys else '#de9471'
  alias=building_number(group,j)
  number=f'（{alias}）' if alias else ''
  path(outline(buildings[key]),f'inkscape:label="{name}{number}" fill="{col}" stroke="#a25c44" stroke-width="1.1"',f'b-{key}')
 end()
# additional approximate outlines of canteen and education complex from the road plan
for name,pts in [('qinye',[(842,887),(854,880),(874,885),(894,898),(886,922),(867,923),(844,911),(836,899)]),('yifu',[(684,899),(730,920),(726,933),(678,913)]),('school',[(678,924),(690,930),(684,944),(712,957),(705,971),(673,956),(666,939)]),('westhall',[(225,924),(260,924),(260,938),(225,938)])]:
 path(d(pts,True),'fill="#e9af8d" stroke="#a9684e" stroke-width="1.1"','sketch-'+name)
end()

