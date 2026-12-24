from data import *
import numpy as np
from shapely.geometry import Polygon,LineString,Point
import pyproj
from geographiclib.geodesic import Geodesic
project=pyproj.Proj(proj='aeqd',lat_0=24.439,lon_0=118.094,ellps='WGS84',units='m')
x0,y0=project(118.087,24.449)
def metric(lon,lat):
 x,y=project(lon,lat)
 return (x-x0,y0-y)
p.update({i:metric(*v) for i,v in ll.items()})
def center(i):
 if str(i) in p:return p[str(i)]
 return Polygon(coords(str(i))).centroid.coords[0]
controls=[('明培体育馆',151338227,285,519),('国光三',459839525,596,247),('囊萤楼',156122793,302,471),('建文楼',560033662,557,356),('凌云10',560035888,761,304),('芙蓉三',156166982,642,426),('上弦场球场',1485932619,522,715),('石井6',560033598,861,672)]
checks=[('游泳馆',151338237,260,573),('亦玄楼',560033656,374,354),('建南大会堂',560033573,529,651),('演武场球场',1485989280,379,601),('芙蓉餐厅所在楼',560033614,792,569),('自钦楼',154987228,661,568),('南光餐厅',154987224,625,612),('国光一',459839527,573,304),('科学艺术中心',154987231,535,567),('芙蓉四',154987217,706,576)]
def fit(A):
 u=np.array([complex(x,y) for n,i,x,y in A])
 v=np.array([complex(*center(i)) for n,i,x,y in A])
 return np.linalg.lstsq(np.stack([u,np.ones_like(u)],axis=1),v,rcond=None)[0]
a,b=fit(controls)
def pred(x,y):
 v=a*complex(x,y)+b
 return v.real,v.imag
def inv(x,y):
 v=(complex(x,y)-b)/a
 return v.real,v.imag
def report():
 print(a,b,abs(a))
 for n,i,x,y in controls+checks:print(n,*(round(q,1) for q in center(i)),*(round(q,1) for q in inv(*center(i))),round(math.dist(center(i),pred(x,y)),1))
 for i in [3050323611,1641610549,1362798450,152570665,155906958]:print(i,inv(*center(i)))
if __name__=='__main__':report()

