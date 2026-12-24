from render import *
import re,json
svg=Path('../厦门大学思明校区.svg').read_text(encoding='utf8')
doc=ET.fromstring(svg)
assert svg in Path('../校园测距.html').read_text(encoding='utf8')
assert not doc.findall('.//{*}image')
keys=[el.get('id') for el in doc.iter() if el.get('id')]
assert len(keys)==len(set(keys))
def svgcenter(i):
 el=doc.find('.//*[@id="b-'+str(i)+'"]')
 if el is None:el=doc.find('.//*[@id="w'+str(i)+'"]')
 pts=re.findall(r'(-?[\d.]+),(-?[\d.]+)',el.attrib['d'])
 return Polygon([(float(x),float(y)) for x,y in pts]).centroid.coords[0]
def calc(n):
 title,i,x,y=checks[n]
 return title,i,x,y,svgcenter(i)
print('map features',len(doc.findall('.//*[@data-name]')),len(keys))
cr=[]
for n,i,x,y in controls:
 cr.append(f'| {n} | {i} | {x}, {y} | {center(i)[0]:.1f}, {center(i)[1]:.1f} | {math.dist(center(i),pred(x,y)):.1f} |')
print(*cr,sep='\n')
vr=[]
for j,k in [(0,4),(1,3),(2,7),(5,9),(6,8),(3,2),(4,5),(1,2)]:
 n,i,x,y,v=calc(j)
 m,l,xx,yy,w=calc(k)
 a1=math.dist(pred(x,y),pred(xx,yy));a2=math.dist(v,w);err=abs(a1-a2)
 vr.append(f'| {n} → {m} | {a1:.1f} | {a2:.1f} | {err:.1f} | {err/a1:.2%} | {"通过" if err<=max(5,.05*a1) else "超出"} |')
print(*vr,sep='\n')
checkpoint=[f'| {n} | {i} | {x}, {y} | {svgcenter(i)[0]:.1f}, {svgcenter(i)[1]:.1f} | {math.dist(svgcenter(i),pred(x,y)):.1f} |' for n,i,x,y in checks]
ge=[]
for i,j in [('3050323611','1641610549'),('1641610564','3050323611'),('1641610564','1641610549'),('3051174695','1641610549'),('3051160193','1641610564')]:
 d1=Geodesic.WGS84.Inverse(*ll[i][::-1],*ll[j][::-1])['s12']
 d2=math.dist(p[i],p[j])
 ge.append(f'| {i} → {j} | {d1:.4f} | {d2:.4f} | {abs(d1-d2):.6f} |')
print(*ge,sep='\n')
print('intersections',[(i,j,round(pg.intersection(LineString(v[i])).length,1)) for k,v in roads.items()for i in v for j,pg in buildings.items() if pg.intersection(LineString(v[i])).length>0])
print('water',[(i,j,round(poly(j).intersection(LineString(v[i])).length,1)) for k,v in roads.items()for i in v for j in [177695044,152570681,156166000] if poly(j).intersection(LineString(v[i])).length>0])
if Path('notes.md').exists():
 s=Path('notes.md').read_text(encoding='utf8')
 for key,val in [('CONTROL',cr),('CHECKS',checkpoint),('VERIFY',vr),('GEO',ge)]:s=s.replace('%%'+key+'%%','\n'.join(val))
 Path('../使用与校准说明.md').write_text(s,encoding='utf8')
