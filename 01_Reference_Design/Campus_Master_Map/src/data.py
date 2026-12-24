import xml.etree.ElementTree as ET, collections, math, os, sys
from pathlib import Path
os.chdir(Path(__file__).parent)
sys.path.insert(0,'lib')
r=ET.parse('map.osm')
def tags(w):return {t.get('k'):t.get('v') for t in w.findall('tag')}
ll={w.get('id'):(float(w.get('lon')),float(w.get('lat'))) for w in r.findall('node')}
node={w.get('id'):tags(w) for w in r.findall('node')}
ways={w.get('id'):([n.get('ref') for n in w.findall('nd')],tags(w)) for w in r.findall('way')}
def xy(lon,lat):return (lon-118.087)*101410,(24.449-lat)*110758
p={i:xy(*ll[i]) for i in ll}
def coords(i):return [p[j] for j in ways[i][0]]
def box(l):
 x,y=zip(*l)
 return [round(j) for j in [min(x),min(y),max(x),max(y)]]
if __name__=='__main__':
 for i,(nodes,t) in ways.items():
  if 'name' in t or 'natural' in t or 'sport' in t:
   print(i,t.get('name',''),t.get('highway',t.get('sport',t.get('natural',''))),*box(coords(i)))
 for i,t in node.items():
  if 'name' in t and 300<p[i][0]<2400 and 200<p[i][1]<2000:print(i,t['name'],*(round(j) for j in p[i]))

