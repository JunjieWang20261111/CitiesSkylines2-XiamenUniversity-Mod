# Phase 2B 英雄地标规格书 — 厦门大学经济学院大楼（`XMUSchoolOfEconomics`）

> **状态**：✅ 已完成全套 `2048×2048` CS2 五图集 PBR 纹理、5 组高精度多翼建筑 FBX（`LOD0` + `_Win` + `_Gls` + `LOD1` + `LOD2`）、`settings.json`、`pack_cs2_textures.py --validate`（`0 error(s)`）以及 **6 视角 Cycles 背面剔除（Backface Culling）实景级 QA 审查**  
> **蓝图编号**：`b-409154035`（`01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`，西区教学片区 Tier 1 英雄建筑）  
> **资产内部名**：`XMUSchoolOfEconomics`（纯 ASCII 驼峰、零下划线，完全符合 CS2 AssetPipeline 规范）  
> **母版工程**：`02_Blender_Models/P2B_SchoolOfEconomics/XMUSchoolOfEconomics_Master.blend`  
> **交付目录**：`04_ProjectFiles/XMUSchoolOfEconomics/`（纹理主源同步备份于 `03_Texture_Sources/P2B_SchoolOfEconomics/`）

---

## 一、精确蓝图对齐、局部包围盒与邻楼防碰撞核验

本资产严格依据 `CS2_Campus_Blueprint_v4.json` 中 **`b-409154035`（经济学院）** 真实多边形包络（目标 `118.6m × 69.3m`）以及 `90_西区卫星俯视.png` 进行 1:1 测绘还原，并将主南立面（三拱门廊与「經濟樓」中央山花塔）精确朝向 **Blender `-Y`（导出至 CS2 Unity 后为 `+Z` 正南正面）**，底面严格归零 `Z = 0.00m`、原点 `(0, 0, 0)` 位于地面几何中心：

| 参数项 | 实测 / 锁定值 | 说明 |
| :--- | :--- | :--- |
| **局部尺寸 (`W × D × H`)** | **`117.80 m × 68.47 m × 24.47 m`** | 严格落入 `118.6m × 69.3m` 蓝图包络内，塔尖高 `24.47m` 匹配 `P0` 天际线基准 `24.0m` |
| **局部包围盒（Blender 米制）** | `X ∈ [-58.80, +59.00]` / `Y ∈ [-34.10, +34.37]` / `Z ∈ [0.00, 24.47]` | 原点 `(0, 0, 0)` 严格居中于地面中心；主入口面向 `-Y` |
| **蓝图原始锚点 (`b-409154035`)** | `cs2_x = -334.50`, `cs2_z = -177.50`, `rot_y_deg = -10.7°` | 蓝图 JSON 原始多边形质心与长轴角（数学平面 `atan2(dz, dx)`） |
| **精确居中贴合摆放坐标（CS2）** | **`cs2_x = -333.52`**, **`cs2_z = -179.87`** | 因原点从蓝图质心平移 `(CX_SHIFT=+1.40m, CY_SHIFT=+2.15m)` 至外框中心，折合世界偏移 `(Δx=+0.98m, Δz=-2.37m)` |
| **CS2 / Unity 旋转角** | **`rot_y = +10.7°`**（对应蓝图 `rot_y_deg = -10.7°`） | Blender 本地 `+X` 经 `axis_forward='-Z', axis_up='Y', bake_space_transform=True` 对应 Unity `+X`，在 Unity 左手系中顺时针转 `+10.7°` 精确对齐校园南向轴线 |
| **东侧邻楼净距（亦玄楼 `b-560033656`）** | **`≥ 3.91 m`**（精确摆放）/ **`≥ 5.31 m`**（直接放原始锚点） | 东露台东南切角严格复刻蓝图 `(+35,-17) → (+42,-9)`，东北副楼位于亦玄楼以北 `19.5m`，**零穿模碰撞** |
| **南侧邻楼净距（化学楼 `b-156165997`）** | **`> 34.0 m`** | 南门廊三级台阶止于蓝图南沿，与化学楼之间保留开阔的南侧银杏/棕榈入口广场，**零穿模碰撞** |

---

## 二、五大建筑体量与实景照片忠实还原清单

基于 `01_Reference_Design/P2_Hero_Photos/06_SchoolOfEconomics/`（`02_经济楼正面全景.webp`、`03_入口斜视.jpg`、`04_棕榈庭院.jpg`、`05_屋顶连桥与内院.jpg`、`06_扩建翼与主楼斜俯视.png`）与 `90_西区卫星俯视.png` 逐项复刻：

1. **标志性 6 层中央山花塔楼与三拱白花岗岩门廊（对照 `02`、`03`）**：
   - **三拱半圆券花岗岩门廊**：宽 `14.4m`、出挑 `3.6m`，下托三级暖红陶花岗岩台阶与双侧花岗岩墩座，四根方形分缝白石柱墩承托三道真实多段半圆拱券与凸起拱饰，东西两侧同步开半圆通廊拱，天花底面带暗藏暖光筒灯；门额正中镌刻 **`廈門大學經濟學院 / SCHOOL OF ECONOMICS`**；门廊内设暖光深铜框三开间玻璃大门与传统木牌匾。
   - **6 层中央主体塔楼**：两侧通高镶嵌极具辨识度的**红砖+白石交错隅石壁柱（Quoin Pilasters）**，2F–4F 为经典三开间红砖窗下墙与白色水平腰线，5F 顶层过渡为纯白双壁柱古典柱式窗间；顶部高耸**闽南欧式双曲折线白石山花（Ogee Minnan Gable）**，内嵌经纵横比精准校正的**圆形鎏金厦大校徽浮雕**与黑铜楷体立体大字 **`經濟樓`**（`simkai.ttf`），其后覆盖橙红嘉庚双坡筒瓦屋顶与北侧对称白石山花。
2. **对称主合院双翼与棕榈内庭院（对照 `02`、`03`、`04`）**：
   - 南翼 4 层：1F 为白墙+经典**半圆拱券窗列**配红砖勒脚，2F–4F 呈鲜明的**白粉墙+暖红砖窗间横带+连续现代横条 `_Win` 视差窗**，屋面为带枣红压顶的翠绿平屋顶露台；西南角设带巨型半圆白石浮雕拱饰与红砖基座的转角体量（完全吻合 `06` 右下角）。
   - 内庭院与北合院条楼：北侧内院立面还原 `04_棕榈庭院.jpg` 标志性的**深凹白框现代柱廊窗格与红砖基脚**，西山墙设第二座曲折白石山花（吻合 `06` 中右）；中庭内置灰褐仿砖铺装步道、白石镶边绿化树池与低矮灌木绿篱，东端以 2 层架空白色连廊衔接。
3. **东侧切角红陶露台、采光天窗中庭与现代钢玻空中连桥（对照 `05`、`90`）**：
   - 2 层东侧裙房采用精确匹配蓝图东南切角的红陶方砖大露台，上置深灰钢架双坡透明采光天窗（`_Gls` 零材质玻璃）。
   - 北侧内院光井上方架设**现代深灰钢架百叶玻璃空中连桥**（Z=`12.2–16.35m`，带水平金属遮阳栅与双面 `_Gls` 透明玻璃）及下层**弧形拱顶玻璃连廊**（Z=`7.6–10.6m`），外加东侧空中玻璃连桥，立体串联老楼与北扩建翼。
4. **北侧现代主翼「`ECONOMICS`」屋顶花园与东北阶梯副楼（对照 `90`）**：
   - 5 层北翼红砖白带现代立面，屋面围绕红陶铺装与中央抬升白石框绿化花园，以深浅常绿灌木拼出醒目的航拍地标字样 **`ECONOMICS`**（高空鸟瞰清晰可辨）。
   - 东北角 L 形阶梯 5 层副楼及屋顶电梯机房，与南侧亦玄楼保持 `19.5m` 开阔间距。
5. **西侧弧形转角红砖扩建翼、嘉庚橙红坡顶与圆形鼓楼（对照 `06`、`90`）**：
   - 西端朝演武路出挑 5 层**弧形白石转角塔楼（Curved Prow）**，横向分缝石材立面高悬竖排楷体大字 **`經 / 濟 / 樓`**，顶覆 4 段精细平铺的橙红嘉庚筒瓦坡顶。
   - 西北斜向贴路扩建翼采用 `06` 左侧经典的**7 道外凸暖红砖竖向壁柱 + 白色楼层腰线 + 深凹竖向 `_Win` 窗槽 + 顶层白墙方形高窗列**，上覆完全闭合无渗漏的斜脊橙红嘉庚筒瓦大坡顶、屋顶采光阁楼，以及东北转角**红砖白顶圆形鼓楼（Rotunda Drum）**。

---

## 三、`2048×2048` CS2 五图集 PBR 纹理布局（`generate_p2b_economics_textures.py`）

所有贴图均为 **`2048×2048`** 统一分辨率，`_Normal` 严格 OpenGL `+Y` 高度场法线，`_MaskMap` 严格 `R=Metallic / G=Coat / B=0 / A=Glossiness`，`_ControlMask` 对门廊天花/竖向牌匾/入口门厅设置 `A=255` 防积雪；**`_Emissive.png` 严格全黑 `(0, 0, 0)`（`max == 0`）**，遵循 CS2 `v1.7.0f1` 引擎实机规则（避免 `StaticObject` 默认 `DecorativeLight` 500% HDR 全天白日过曝），全部日夜自动切换灯光（含主三拱门廊玻璃大堂门）交由零材质 `_Win.fbx` 原生着暗/夜亮着色器接管：

| UV 行区 | 纹理区块 | 材质/文字用途 |
| :--- | :--- | :--- |
| **Row 0 (`v: 0.75–1.00`)** | `WHITE_STUCCO` / `RED_BRICK` / `ROOF_JIAGENG_TILE` / `WHITE_STONE_BLOCKS` | 米白立面粉刷、暖陶红砖错缝砌墙、橙红嘉庚筒瓦垄、分缝白花岗岩条石 |
| **Row 1 (`v: 0.50–0.75`)** | `GABLE_PLAQUE_MAIN` / `PORTICO_PLAQUE_FRIEZE` / `ROOF_ECONOMICS_GARDEN` / `WEST_PROW_PLAQUE_VERT` / `QUOIN_PILASTER` / `GREEN_ROOF_DECK` | 中央山花校徽+「經濟樓」（纵横比精确预校正）、门廊「廈門大學經濟學院 / SCHOOL OF ECONOMICS」、北楼屋顶「ECONOMICS」灌木花园、西弧形角楼竖排「經/濟/樓」、红砖白石隅石壁柱、翠绿平屋面防水层 |
| **Row 2 (`v: 0.25–0.50`)** | `TERRACOTTA_TERRACE` / `COURTYARD_PAVING` / `COURTYARD_GREENERY` / `DARK_STEEL_FRAME` | 红陶露台与门廊台阶方砖、棕榈庭院灰褐地砖、灌木树池绿化、深灰金属钢架与窗框 |
| **Row 3 (`v: 0.00–0.25`)** | `WHITE_CORNICE_TRIM` / `CRIMSON_COPING` / `ENTRANCE_LOBBY_WARM` / `LOD_FACADE_BAND` / `COURTYARD_SOFFIT` | 白色古典檐口线脚、枣红女儿墙压顶、三拱门厅暖光玻璃大门、LOD1/LOD2 远景窗砖带、门廊筒灯天花 |

---

## 四、网格指标、子网格与 CS2 验证结果

全部 5 份 FBX 均严格遵循 `FBX_SCALE_NONE`、`axis_forward='-Z'`、`axis_up='Y'`、`bake_space_transform=True`、`mesh_smooth_type='FACE'`、`use_tspace=True` 导出并已完成二次导入核验：

| 交付文件 (`04_ProjectFiles/XMUSchoolOfEconomics/`) | 角色 | 面数 | 顶点数 | 材质数 | 实测尺寸 / 占比核验 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `XMUSchoolOfEconomics.fbx` | **LOD0 主体精模** | **`6,106`** | **`12,680`** | `1` (`XMUSchoolOfEconomics`) | `117.80 × 68.47 × 24.47 m`（远低于 35k/65.5k 顶点上限） |
| `XMUSchoolOfEconomics_Win.fbx` | **3D 视差内景窗** | **`673` quads** | `2,692` | **`0`**（严格无材质） | 覆盖全楼群 1F 拱窗、**主三拱门廊大堂玻璃门+亮窗**、2F–5F 横条窗、斜翼窗与圆鼓高窗（白日全暗、夜晚暖亮） |
| `XMUSchoolOfEconomics_Gls.fbx` | **透明结构玻璃** | **`16` quads** | `64` | **`0`**（严格无材质） | 东露台采光天窗 + 高空钢玻连桥双面幕墙 + 拱形连廊顶棚（纯透明非自发光） |
| `XMUSchoolOfEconomics_LOD1.fbx` | **中距 LOD1** | **`2,309`** | `5,878` | `1` (`XMUSchoolOfEconomics`) | 占 LOD0 面数 **`37.8%`**（严格 `< 50%`），保留完整五翼、三拱、山花与屋顶花园 |
| `XMUSchoolOfEconomics_LOD2.fbx` | **远距 LOD2** | **`88`** | `158` | `1` (`XMUSchoolOfEconomics`) | 严格 `< 220` 面，保持高空辨识度与完整多翼剪影 |
| `settings.json` | 共享贴图配置 | — | — | 10 条 `sharedAssets` | 将 `_LOD1_*` 与 `_LOD2_*` 全 5 张贴图映射至主图集 |
| **纹理与命名合规审计** | `pack_cs2_textures.py --validate` | — | — | **`0 error(s)`** | 全 5 张 `2048×2048` 通道、无下划线 ASCII 路径与主 FBX 均通过 |

---

## 五、背面剔除 Cycles QA 渲染与一键复现命令

全部 6 视角 QA 图均在 Cycles 中强制接入 `Geometry.Backfacing -> MixShader -> Transparent BSDF`（模拟 Unity/CS2 严格单面背面剔除），实查零反转面、零屋顶破洞、零拉伸错位：
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_01_front_portico_hero.png` — 正南入口三拱门廊与 6 层「經濟樓」中央山花塔主视角
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_02_west_curved_wing_aerial.png` — 西南斜俯视（西弧形「經/濟/樓」转角楼 + 西南拱饰体量 + 嘉庚橙红坡顶）
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_03_courtyard_skybridge.png` — 东南高角（棕榈内院柱廊 + 东切角红陶露台 + 采光天窗 + 北翼立面）
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_04_satellite_topdown.png` — 正顶卫星航拍视角（全楼群轮廓闭合度 + 「ECONOMICS」屋顶花园 + 圆形鼓楼）
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_05_nw_diagonal_and_skybridge.png` — 西北斜向红砖壁柱扩建翼、顶层方窗列、嘉庚斜脊大坡顶与西弧形楼特写
- `02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_06_rear_ne_and_lods.png` — 东北背立面暨 **LOD0 / LOD1 / LOD2** 同框背面剔除对比

### 一键完整复现
```powershell
py 06_Scripts/generate_p2b_economics_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p2b_economics.py
py 06_Scripts/pack_cs2_textures.py --validate --name XMUSchoolOfEconomics --dir 04_ProjectFiles/XMUSchoolOfEconomics
```

---

## 六、建议本地化词条（供总控合入 `05_UI_Localization/`）

### `en-US`
```json
{
  "Assets.NAME[XMUSchoolOfEconomics]": "XMU School of Economics Complex",
  "Assets.DESCRIPTION[XMUSchoolOfEconomics]": "Multi-wing landmark home of Xiamen University's School of Economics in the Siming West Academic District, uniting the classical curved-gable Economics Building and grand three-arch portico with an inner palm courtyard, modern glass skybridges, an ECONOMICS rooftop garden, and the curved red-brick west extension wing."
}
```

### `zh-HANS`
```json
{
  "Assets.NAME[XMUSchoolOfEconomics]": "厦门大学经济学院大楼（经济楼）",
  "Assets.DESCRIPTION[XMUSchoolOfEconomics]": "位于思明校区西区教学片区的厦门大学经济学院标志性多翼建筑群，融合标志性六层闽南曲折山花「经济楼」主塔、白石三拱门廊、棕榈内庭院、现代钢玻空中连桥、北楼「ECONOMICS」屋顶花园以及西侧弧形转角红砖嘉庚坡顶扩建翼。"
}
```
