from render import *
g('labels','中文标注','style="paint-order:stroke fill;stroke:#fffdf5;stroke-width:4.5"')
def place(x,y,title,size=17,deg=0,c='#383f39',level=1,weight=600):
 rot=f'transform="rotate({deg} {x} {y})"' if deg else ''
 tag(x,y+round(size*.35),title,size,c,weight,extra=f'{rot} data-name="{title}" data-level="{level}"')
for x,y,s,size in [(264,786,'经济学院',18),(333,813,'亦玄楼',13),(474,853,'图书馆',22),(265,884,'化学楼',15),(211,917,'卢嘉锡楼',12),(246,967,'化学报告厅',12),(346,975,'基金楼',12),(179,1096,'明培体育馆',15),(136,1188,'王清明游泳馆',15),(616,1181,'科学艺术中心',17),(596,1322,'建南大会堂',20),(506,1335,'南安楼',14),(411,1374,'成义楼',14),(685,1356,'南光楼',14),(652,1249,'人类博物馆',13),(829,1182,'自钦楼',14),(762,1256,'南光餐厅',13),(868,901,'勤业餐厅',16),(926,942,'勤业片区',14),(1050,1181,'芙蓉餐厅',17),(1027,1134,'东苑餐厅',13),(789,943,'芙蓉三',13),(699,917,'逸夫楼',14),(642,819,'建文楼',15),(702,850,'克立楼',13),(642,583,'科学楼',16),(804,610,'凌峰片区',15),(746,754,'大南片区',15),(847,739,'敬贤片区',15),(987,775,'凌云片区',17),(828,1341,'南光片区',16),(1110,1341,'石井片区',16),(920,1451,'白城片区',15),(956,1197,'芙蓉片区',16),(818,1232,'三家村广场',14),(478,1244,'鲁迅广场',13),(333,1110,'陈嘉庚铜像',12),(934,1096,'东苑体育场',16),(345,1237,'演武场',21),(585,1427,'上弦场',21)]:
 place(x,y,s,size,level=2 if size<15 else 1)
# Keep the individual building names aligned with their façades. The
# projected centroids are also used as the web search targets.
for group,(title,wings,_) in groups.items():
 g('names-'+group,title+'楼名','style="stroke-width:2.6"')
 for j,(key,name) in enumerate(wings,1):
  pt=buildings[key].centroid
  x,y=round(pt.x,1),round(pt.y,1)
  size=11 if key=='songen' else 14 if key=='qunxian' else 10 if len(name)==5 else 11.5
  if group=='nanqiang':size=[11.5,9.5,8][j-1]
  if group=='guoguang':size=12
  deg={'qunxian':26,'jiageng':24,'nanqiang':-2,'guoguang':24}[group]
  number=building_number(group,j)
  meta=f'data-name="{name}" data-location="{x},{y}" data-building="b-{key}" data-group="{title}" data-level="{1 if key in primary_keys else 2}"'
  if number:meta+=f' data-number="{number}"'
  if group=='nanqiang' and j!=1:meta+=' stroke-width="1.7"'
  add(f'<g transform="translate({x} {y}) rotate({deg})">')
  tag(0,round(size*.35,1),name,size,'#412e28',700,extra=meta)
  if number:
   offset=-10 if j!=3 else -12
   tag(0,offset,number,9,'#75402b',600,extra=f'data-level="2" data-offset="{offset}"')
  end()
 end()
# Only the web overview substitutes a group name for closely spaced labels.
for x,y,title in [(695,674,'国光楼群'),(452,965,'南强楼群')]:
 tag(x,y,title,17,'#383f39',extra='data-overview="true" display="none"')
for x,y,name in [(293.5,994.5,'同安二'),(365,1027,'群贤二'),(439.6,1066,'集美二')]:
 place(x,y,name,11,26,level=2)
for x,y,s,size,rot in [(682,1089,'芙蓉湖',23,0),(375,882,'化学湖',14,0),(1341,985,'思源谷',21,20),(1340,1007,'（情人谷）',13,20),(452,710,'放生池',14,22),(951,1578,'白城沙滩',17,9)]:
 place(x,y,s,size,rot,'#216878',1 if size>14 else 2)
for x,y,s,size,rot in [(390,731,'思明南路',16,22),(148,894,'演武路',15,-85),(90,1248,'大学路',15,32),(497,1468,'大学路',15,10),(1285,1617,'环岛南路',16,22),(247,1581,'演武大桥',16,6),(708,879,'大南路',14,25),(837,1084,'芙蓉路',14,79),(579,1228,'芙蓉路',13,0),(396,1142,'群贤路',14,27),(1286,1200,'芙蓉隧道',19,-4)]:
 place(x,y,s,size,rot,'#546c60',2 if size<16 and s not in ('群贤路','大南路','芙蓉路') else 1,500)
place(419,612,'南普陀寺',20,0,'#887c61')
place(83,866,'厦大西村',15,0,'#887c61')
place(121,1094,'访客中心',12,-60,level=2)
end()
g('gates','出入口')
for x,y,s,tx,ty in [(158,1016,'厦大西村校门',43,1018),(572,819,'大南校门',532,772),(1035,1484,'白城校门',1120,1516),(232,1335,'厦大南门',162,1379),(316,1373,'大学路校门',292,1436),(1120,1212,'隧道西口',1216,1152)]:
 w=len(s)*17+22
 path(d([(x,y),(tx,ty)]),'stroke="#155954" fill="none" stroke-width="1.7"')
 circle(x,y,10,'fill="#155954" stroke="#fff" stroke-width="2.5"')
 path(f'M{x-5} {y-4}h10m-9 2v6m8-6v6','fill="none" stroke="#fff" stroke-width="1.6"')
 block(tx-w/2,ty-15,w,30,'#155954',6)
 tag(tx,ty+6,s,17,'white',600,extra=f'data-name="{s}" data-location="{x},{y}"')
end()
g('directions','周边方向')
for x,y,s in [(1468,1154,'曾厝垵学生公寓'),(1380,1555,'海韵园')]:
 tag(x-39,y+5,s,17,'#3b675d',600,'end')
 path(f'M{x-28} {y}h25l-8 -7m8 7 -8 7','fill="none" stroke="#3b675d" stroke-width="2.5"')
end()
end()
g('margins','标题、比例尺与图例')
block(-85,1665,1610,105,'#fffdf7')
block(-39,449,7,91,'#b8593d')
tag(-11,472,'厦门大学',25,'#a14831',700,'start',extra='letter-spacing="5"')
tag(-12,533,'思明校区平面图',43,'#184c48',700,'start',extra='letter-spacing="2"')
tag(-11,565,'XIAMEN UNIVERSITY   /   SIMING CAMPUS',14,'#59716a',600,'start',extra='letter-spacing="1.8"')
g('compass','指北针')
tag(1450,469,'N',23,'#194741')
path('M1450 479 1434 544 1450 532 1466 544Z','stroke="#194741" stroke-width="2" fill="white"')
path('M1450 479 1434 544 1450 532Z','fill="#194741"')
end()
for x,title,color in [(-40,'建筑','#e5ac8a'),(56,'绿地','#b3d2a7'),(152,'水域','#9cd4de'),(248,'运动场','#88bd95'),(367,'主路','#fff'),(464,'步道','#fff'),(564,'隧道','#6d8978'),(666,'校区范围','#6d8978')]:
 if x<360:block(x,1690,25,16,color,3)
 elif x<560:
  width=9 if x==367 else 4
  for w,col in [(width+3,'#c9c5ac'),(width,'white')]:path(f'M{x} 1698h26',f'stroke="{col}" stroke-width="{w}"')
 else:path(f'M{x} 1698h27',f'stroke="{color}" stroke-dasharray="5 5" stroke-width="{5 if x==564 else 2}"')
 tag(x+36,1704,title,17,'#345750',500,'start')
tag(-40,1744,'校园示意图   ·   距离为水平估算值      /      地理数据 © OpenStreetMap contributors   ·   openstreetmap.org/copyright      /      参考 厦门大学校园道路平面图',14,'#596c64',400,'start')
g('scalebar','图形比例尺','transform="translate(1241 1717)"')
for i in range(4):block(50*i,0,50,10,'#204943' if i%2==0 else 'white',extra='stroke="#204943" stroke-width="1.5"')
for i in [0,50,100,200]:tag(i,-11,str(i),16,'#204943')
tag(218,10,'米',16,'#204943')
end()
end()
