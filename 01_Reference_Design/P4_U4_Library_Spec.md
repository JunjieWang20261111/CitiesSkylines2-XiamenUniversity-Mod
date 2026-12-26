# U4 厦门大学图书馆 · XMULibrary

## 挂接与蓝图定位

`XMULibrary` 为 `XMUCampusBase` 的固定 `BuildingExtensionPrefab`。主网格、两档 LOD、窗和玻璃均在校园世界坐标中建模，挂接时位置和旋转均设为零，缩放设为 1。按 v4.2 约定增加 2,500 个学生名额，建造费 ₡1,100,000，月维护费 ₡42,000，定位为改善毕业率及科研效率。数值待总装配置。

读取 [蓝图](Campus_Master_Map/CS2_Campus_Blueprint_v4.json) 的 `b-409154036`，CS2 锚点为 `(-134.4, -158.8)`，方位 `+11.6°`，蓝图标注长宽 131.7 × 96.5 m，占地 8,167.4 m²。三档台基直接使用 `poly_cs2` 七点，Y 取反后为下列 Blender 米制坐标。

```text
(-194.0, 194.8)  (-177.0, 105.0)  (-151.3, 109.5)  (-152.6, 123.0)
(-71.5, 136.2)   (-62.7, 180.1)   (-163.5, 200.7)
```

按原轮廓落位后无需再旋转。主入口沿第 5 至 6 点的斜边，两翼按蓝图校园北向校正。实建外包范围为 X −194.0 至 −62.7 m、Y 105.0 至 200.7 m、Z 0 至 23.95 m。台基顶面高 0.245 m，周边侧裙垂直到地。东侧 22 级台阶净宽 22.45 m，平台高 3.70 m。西侧 24 级台阶净宽 8.62 m，平台高 4.11 m。平台、屋顶及门窗高度按照片比例估算。

根据 `P4_U1U4_Photos/04_Library` 的 01–06 复原双塔、双语馆名、东侧中央高拱与六个小拱、西侧五拱及带柱连桥。07–11 用于比对南侧入口、内庭、绿化屋顶和玻璃采光带。两侧馆名由底色、浅色倒角、深色阴影和金属度表现。

## 几何与贴图验收

下表数据来自 [audit.json](../02_Blender_Models/P4_U4_Library/audit.json)。面角数可作为按独立 UV 与硬法线拆点的保守参考。

| FBX | 顶点 | 多边形 | 三角形 | 面角 | 材质槽 |
| --- | ---: | ---: | ---: | ---: | ---: |
| XMULibrary | 24,441 | 10,789 | 21,329 | 42,907 | 1 |
| XMULibrary_LOD1 | 6,345 | 2,749 | 5,249 | 10,747 | 1 |
| XMULibrary_LOD2 | 224 | 145 | 271 | 561 | 1 |
| XMULibrary_Win | 2,420 | 605 | 1,210 | 2,420 | 0 |
| XMULibrary_Gls | 60 | 15 | 30 | 60 | 0 |

- LOD1 面数为主网格的 25.48%。LOD2 保留双塔、四座小坡顶和内庭轮廓。所有网格的 `low_horiz(<0.10m)`、`down_horiz` 和退化面统计均为 0。
- 用 Phase 3 脚本生成化学湖及步道的凸包，三档至台基最小净距依次为 9.9694、10.8542、11.2099 m。另只读载入 Phase 3 地面母版，三档向上地面面片与七点台基的投影相交数均为 0。
- 五个 FBX 单独回读均为零原点。主网格与两档 LOD 各有一个同名 `XMULibrary` 材质，`_Win`、`_Gls` 均为零材质。夜窗交由引擎处理，门厅玻璃在独立外层。
- 五贴图均为 2048 × 2048。BaseColor 全不透明，Normal 由 [程序化高度图](../03_Texture_Sources/P4_U4_Library/Relief.png) 生成 OpenGL +Y 法线，MaskMap 的 B 最大值为 0，ControlMask 的 RGB 全零，Emissive 的 `emis_max == 0`。`settings.json` 含十条 `sharedAssets`。项目校验器返回 `0 error(s)`。

## 复现与图检

在仓库根目录执行下列 PowerShell 命令。建模脚本只读调用 Phase 3 的 FBX 导出函数，保留 `FBX_SCALE_NONE`、−Z 前向和 Y 向上等参数。预览用地面及玻璃材质在保存母版和导出后才创建。

```powershell
py -B 06_Scripts/generate_p4_u4_library_textures.py
& E:/Blender/blender.exe -b -t 4 --factory-startup --python-exit-code 1 -P 06_Scripts/build_p4_u4_library.py
py -B 06_Scripts/pack_cs2_textures.py --validate --name XMULibrary --dir 04_ProjectFiles/XMULibrary
```

[Blender 母版](../02_Blender_Models/P4_U4_Library/XMULibrary_Master.blend) 和 [六张预览](../02_Blender_Models/P4_U4_Library/previews/) 与 [导入文件](../04_ProjectFiles/XMULibrary/) 配套。Cycles 使用 `ShaderNodeNewGeometry.Backfacing` 控制透明背面。东立面 01 核查双塔与主阶，东南 02 核查两翼衔接，西立面 03 核查五拱、栏杆和前梁匾额，顶视 04 核查台基与天井，近景 05 核查券顶与中英文字，西北 06 核查背立面和屋面。合装与游戏内昼夜表现待统一验收。

2026-12-26 已逐张目检六张成图。西门匾额移至前梁外侧后放大复核，两行文字均完整。主拱上沿已封合，当前视角未见破洞、黑面、截字或浮空。

## 本地化待合入

### en-US

```json
{
  "Assets.NAME[XMULibrary]": "Xiamen University Library",
  "Assets.DESCRIPTION[XMULibrary]": "Twin tiled towers frame the main entrance to the Siming campus library. Reading rooms surround an open courtyard, and a second arcade faces Chemistry Lake. Adds 2,500 student places."
}
```

### zh-HANS

```json
{
  "Assets.NAME[XMULibrary]": "厦门大学 · 图书馆",
  "Assets.DESCRIPTION[XMULibrary]": "思明校区图书馆的红瓦双塔分立于主入口两侧。阅览室围绕天井布置，西侧五拱门廊面向化学湖。升级后增加 2,500 个学生名额。"
}
```
