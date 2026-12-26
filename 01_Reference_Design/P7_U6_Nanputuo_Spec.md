# Phase 7 · U6 南普陀寺

## 挂接

以 [XMUNanputuoTemple](../04_ProjectFiles/XMUNanputuoTemple/) 为固定 BuildingExtensionPrefab，挂接到 XMUCampusBase。将 [XMUNanputuoPagodas](../04_ProjectFiles/XMUNanputuoPagodas/) 作为静态子资产放入该扩展的 ObjectSubObjects。两者均使用位置 (0, 0, 0)、旋转 (0, 0, 0)、缩放 (1, 1, 1)。全包只计一次造价 ₡1,400,000 和月维护费 ₡25,000，学生增量为 0。旅游吸引力和幸福度由总装阶段配置。

主殿和配套部分合并前共有 34,173 个 Blender 顶点。按独立 UV 和面法线估算，导入时可能需要 83,614 个顶点，超过 16 位索引上限。因此采用契约的同源拆分方案。双塔、山门亭、厢房、石庭、回廊和放生池随 Pagodas 一同挂入。该子资产带独立五贴图、窗户、水面、LOD 与 settings.json，不能漏挂或二次平移。

## 测绘与实景

[蓝图](Campus_Master_Map/CS2_Campus_Blueprint_v4.json) 中的 11 处记录均已使用。世界坐标由 X = cs2_x、Y = −cs2_z 直接烘焙，Z 为米制高度。下表尺寸为蓝图槽位，朝向为蓝图原值。脚本对长轴接近南北向的建筑选取垂直的短边作为正立面，局部坐标和旋转记录在 [metrics.json](../02_Blender_Models/P7_U6_Nanputuo/metrics.json)。

| 场所 | npt- 后的 ID | Blender X、Y（m） | rot_y_deg | 蓝图长 × 宽（m） |
| --- | --- | --- | ---: | --- |
| 放生池 | 164548741 | −227.2、249.4 | 12.9° | 90.8 × 42.3 |
| 西厢房、佛学院 | 164548742 | −280.8、339.5 | 17.9° | 48.6 × 15.4 |
| 藏经阁西 | 164548743 | −250.8、357.9 | 19.5° | 16.4 × 14.7 |
| 藏经阁东、法堂 | 164548744 | −220.1、350.6 | 24.1° | 15.0 × 13.8 |
| 天王殿 | 164548745 | −197.2、305.6 | 17.5° | 20.3 × 14.5 |
| 大雄宝殿 | 164548747 | −185.6、328.3 | −72.7° | 21.6 × 21.4 |
| 大悲殿 | 164548749 | −172.2、346.5 | −71.5° | 16.7 × 15.4 |
| 东万寿塔 | 1520559235 | −178.1、279.4 | −72.7° | 13.2 × 12.3 |
| 西万寿塔 | 1520559236 | −244.8、293.9 | −72.7° | 13.2 × 12.3 |
| 山门亭 | 1520559242 | −273.7、273.8 | 13.4° | 6.7 × 6.7 |
| 东厢房、禅堂 | 1593601205 | −152.3、313.1 | 17.1° | 28.2 × 22.3 |

实建外包为 X −307.000 至 −134.000，Y 234.145 至 367.432，Z 0 至 27.200 m。十一级石塔高 27.2 m，八角三重檐大悲殿高 21.68 m。天王殿、大雄宝殿和大悲殿台基分别为 0.92、1.44、2.16 m。测量值来自模型，建筑高度、廊道和装饰尺寸依据照片比例估构。

依据 [本地参考图](P7_U6U7_Photos/) 的全寺航拍与殿顶序列、天王殿 01–03、大雄宝殿 04–06、大悲殿 07–10 及藏经阁 11–12，区分青绿色筒瓦、青灰瓦、暖红瓦沟、蓝底花饰、朱红梁柱及浅色石柱。翘角、剪瓷卷饰、叠檐与塔刹使用几何造型，细部彩绘和石塔佛龛采用程序化图集。天王殿上下两匾从右向左读。东厢房沿用禅堂照片中的红瓦，西厢房依据佛学院照片使用青绿屋面。剪瓷雕、佛龛和斗拱均有低面数简化。庭院留白由原生地形呈现。

### 南界与池岸

原始池岸最南点 Y = 225.8 m，局部低于手册西东端之间的连线。为同时满足道路和边界要求，脚本以放生池 poly_cs2 为外轮廓，在 U6 内按 Y ≥ 254 + 0.55 − 30 × (X + 314) / 182 裁切南岸，合并短折线，再向内偏移构造步道、石岸和池底。蓝图未改动。合装时请以导出轮廓为准，保留北侧曲线与南侧退让。

- 池底 Z = 0.120 m，水面 Z = 0.300 m。水面沿法向向岸内嵌 0.22 m，实建水面 X −270.581 至 −181.598、Y 236.720 至 273.740 m。
- 花岗岩护岸自 0 到 0.460 m，环池步道为 0.245 m，石庭为 0.220 m，衔接步道为 0.220 或 0.245 m。外裙均落至 0。开放区域没有水平地皮。
- 回读九个 FBX，以所有顶点的水平凸包对 Phase 3 地面母版各档网格和其他蓝图项作分离轴检查。25 m 范围筛选出 846 个基础包面和 1 个其他槽位。测得保守投影净距下界分别为 7.8765 m 与 23.6050 m。全包最小南界余量为 0.55 m。

## 导出与验收

2026-12-26 使用 Blender 5.3.1。公制 1:1、FBX_SCALE_NONE、−Z 前向、Y 向上，另启用轴变换烘焙和切线空间。下表为导出网格及回导核对结果，裂点为按 UV 和面法线去重的估算值。

| 网格 | 顶点 | 多边形 | 三角形 | 裂点估算 | 材质数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| XMUNanputuoTemple | 19,097 | 11,758 | 23,338 | 46,720 | 1 |
| Temple LOD1 | 2,324 | 1,425 | 2,768 | 5,484 | 1 |
| Temple LOD2 | 320 | 228 | 408 | 784 | 1 |
| Temple Win | 396 | 99 | 198 | 396 | 0 |
| XMUNanputuoPagodas | 15,076 | 9,324 | 18,480 | 36,894 | 1 |
| Pagodas LOD1 | 3,338 | 2,449 | 4,802 | 9,546 | 1 |
| Pagodas LOD2 | 760 | 575 | 1,064 | 2,064 | 1 |
| Pagodas Win | 436 | 109 | 218 | 436 | 0 |
| Pagodas Wtr | 30 | 28 | 28 | 30 | 0 |

两组 LOD1 面数分别为主网格的 12.12% 和 26.27%。主网格与各 LOD 只有一个与基础资产同名的材质。夜窗仅使用零材质 _Win，水面仅使用零材质 _Wtr。按世界空间三角形法线 |n_z| > 0.7 复核，low_horiz(<0.10 m)、down_horiz 及退化面均为 0，最低水平面不低于 0.12 m。

两个导入目录的 pack_cs2_textures.py 校验均返回 **0 error(s)**。每套 5 张 2048 × 2048 贴图，settings.json 各有 10 条 sharedAssets。BaseColor 全不透明，Normal 为高度场 OpenGL +Y，ControlMask 的 RGB 全零，A 控制去雪。两套 emis_max 和 mask_B_max 均为 0。

## 复现与目检

从仓库根目录在 PowerShell 执行以下命令。纹理脚本使用 NumPy、Pillow 和系统楷体 simkai.ttf，生成 [图集坐标及高度场](../03_Texture_Sources/P7_U6_Nanputuo/)。验证脚本只读加载 P3 地面母版。

~~~powershell
py -B 06_Scripts/generate_p7_u6_nanputuo_textures.py
& E:/Blender/blender.exe -b --factory-startup -t 4 --python-exit-code 1 -P 06_Scripts/build_p7_u6_nanputuo.py
& E:/Blender/blender.exe -b --factory-startup -t 4 --python-exit-code 1 -P 06_Scripts/verify_p7_u6_nanputuo.py
py -B 06_Scripts/pack_cs2_textures.py --validate --name XMUNanputuoTemple --dir 04_ProjectFiles/XMUNanputuoTemple
py -B 06_Scripts/pack_cs2_textures.py --validate --name XMUNanputuoPagodas --dir 04_ProjectFiles/XMUNanputuoPagodas
~~~

[母版](../02_Blender_Models/P7_U6_Nanputuo/XMUNanputuoTemple_Master.blend) 同时包含两套资产，保存后才给窗和水面临时赋予预览材质。Cycles 使用 ShaderNodeNewGeometry 的 Backfacing 输出控制 Transparent BSDF。已逐张检查 [12 张成图](../02_Blender_Models/P7_U6_Nanputuo/previews/)，修正天王殿下匾遮挡、灯笼连接和廊道接缝。最终视角下未见意外破洞、反面黑斑、匾额截字或构件浮空。游戏内水面、昼夜和地形表现待合装验证。

| 文件 | 目检重点 |
| --- | --- |
| 01_South、02_Axial、03_North、04_Plan | 正面、斜角、背面和正北向顶视。检查两资产重合、廊道、轴线、池岸与各建筑相对位置 |
| 05_Tianwang、06_Daxiong、07_Dabei | 双匾、重檐彩脊、八角攒尖顶及台阶。近景相机近裁面避开前方建筑 |
| 08_Pagoda、09_Pond | 塔刹、分层石檐、护岸、池水与步道连接 |
| 10_Scripture、11_Monastery、12_Meditation | 藏经阁与东西厢房的外廊、牌匾、门窗及基座 |

## 本地化待合入

### en-US

~~~json
{
  "Assets.NAME[XMUNanputuoTemple]": "Nanputuo Temple",
  "Assets.DESCRIPTION[XMUNanputuoTemple]": "Twin stone pagodas overlook the pond beside Xiamen University. Follow the covered walkways to the temple halls and the three tiers of sweeping eaves above the octagonal Hall of Great Compassion.",
  "Assets.NAME[XMUNanputuoPagodas]": "Nanputuo Temple Grounds",
  "Assets.DESCRIPTION[XMUNanputuoPagodas]": "The temple’s twin pagodas, pond, pavilion, side halls and covered walkways."
}
~~~

### zh-HANS

~~~json
{
  "Assets.NAME[XMUNanputuoTemple]": "南普陀寺",
  "Assets.DESCRIPTION[XMUNanputuoTemple]": "厦门大学旁，两座万寿塔隔池相望。沿回廊步入天王殿与大雄宝殿，八角大悲殿的三重飞檐在院落后方层层升起。",
  "Assets.NAME[XMUNanputuoPagodas]": "南普陀寺塔院与放生池",
  "Assets.DESCRIPTION[XMUNanputuoPagodas]": "南普陀寺的东西万寿塔、放生池、山门亭、厢房及回廊。"
}
~~~

