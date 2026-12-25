# Phase 3 主地块地面与路网骨架设计规格书（`XMUCampusBase` · `104 × 92` 格）

> **任务通道**：Lane 3GND（Campus Base Ground & Road Skeleton Builder）  
> **资产内部名**（纯 ASCII PascalCase，严禁下划线 `_`）：**`XMUCampusBase`**（主地块 `BuildingPrefab` 骨架 + `XMUCampusBase_Wtr` 化学湖静态水面子网格）  
> **权威事实源**：
> - `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`（全校 193 处地物 + 3 校门 + 陈嘉庚铜像）
> - `01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg`（OSM WGS84 `aeqd` 1u=1m 实测校园路网、广场与化学湖轮廓）
> **生成脚本**：
> - `06_Scripts/generate_p3_campus_base_textures.py`（2048×2048 5 贴图 PBR 生成器，严格零自发光）
> - `06_Scripts/build_p3_campus_base.py`（Blender 5.3.1 无头建模、防碰撞松弛裁剪、LOD1/2、`_Wtr` 导出与背面剔除 Cycles QA）

---

## 1. 锁定坐标体系、地块边界与对齐校验

严格遵循 CS2 与 Phase 0/1/2 已锁定的统一坐标映射（与 `generate_campus_blueprint.py`、`build_p0_campus_massing.py` 完全一致）：

- **坐标转换（经 CS2 `ImportedData/*.Prefab` 实测锁定）**：蓝图 `(cs2_x, cs2_z)` → Blender `(x = cs2_x, y = -cs2_z, z = height)`；FBX 导出使用 `global_scale=1.0`, `apply_unit_scale=True`, `apply_scale_options='FBX_SCALE_NONE'`, `axis_forward='-Z'`, `axis_up='Y'`, `bake_space_transform=True` → CS2 Unity 左手系 `(Unity X = -bx, Unity Y = +bz, Unity Z = -by)`（向北看时西侧 `+X`、东侧 `-X`、南侧临路 `+Z`、北侧 `-Z`；欧拉角 `Unity Euler Y = -Blender RotZ`）。
- **精确地块尺寸**：**`104 × 92` CS2 格 = `832.00m × 736.00m`**（Blender `X ∈ [-416.00, +416.00]`, `Y ∈ [-368.00, +368.00]`, `Z_min = 0.0000m`；由 4 角福建花岗岩校界方墩在 LOD0/1/2 严格锁定精确外框，无需 `Z=0` 假草坪面片）。
- **主接驳临街边（Front）**：南侧大学路 / 环岛南路（CS2 `+Z = +368.0m` = Blender `Y = -368.0m`），面朝演武大桥与白城沙滩。
- **SVG→Blender 实测对齐误差**：以科学艺术中心（`b-154987231`）质心实测校验误差为 **`0.0465m`**（`< 5cm`），完全吻合 Scheme 2 紧凑压缩变换（`ROT_DEG=10.0`, `CORE_SCALE=0.87`, `EAST_SCALE=0.51`, `NORTH_SCALE=0.50`, `SHIFT=(+7.178112, -9.279473)`）。

---

## 2. 防 CS2 地形 Z-Fighting 垂直高程分层与零建筑穿插机制

所有 193 栋校园与升级建筑（Base 167 + U2–U6 26）及陈嘉庚铜像均从 `Z = 0.000m` 拔地而起。经 CS2 `v1.7.0f1` 资产编辑器实机验证：在 `832m × 736m` 超大地块上于 `Z = 0.000m` 铺设假草坪网格会与 CS2 原生地形发生剧烈深度冲突（Z-Fighting / 闪烁），且低于 `10cm` 的薄路片在高空地形 LOD 起伏下亦存在闪烁风险。因此本资产采取**无假草坪原生融合 + `≥ 12cm` 抬升高程栈 + 全落地花岗岩裙边 + 全障碍物程序化松弛与硬裁剪**：

- **零 `Z = 0.000m` 水平面片**：彻底移除草坪平面网格，由 CS2 原生地表草皮无缝呈现校园绿地、四季换色与冬季积雪，且与 6 大升级地块零边界割裂；
- **全 LOD 防闪烁硬门禁**：自动化审计断言 `low_horiz(< 0.10m) == 0` 且 `down_horiz == 0`（覆盖 LOD0 / LOD1 / LOD2）；
- **阶梯清晰 + 全落地裙边**：所有硬质铺装层距 CS2 地形 `≥ 12.0cm`、各层级间距 `≥ 2.5cm`，并沿道路/广场/步道/环岛外缘垂落花岗岩侧裙直抵 `Z = 0.000m`，近景街景绝无悬空缝隙！

| 高程层 (`Z`) | 构造内容 | 防重叠 / 接驳规则 |
| :---: | :--- | :--- |
| **`0.000m`** *(仅底边)* | 全部裙边、路缘石、护岸、围墙与四角界墩底面（**零水平面片**） | CS2 原生地形直承校园草坪、193 栋建筑基础与 6 大升级预留绿地，**100% 零 Z-Fighting** |
| **`0.120m`** | 校园边缘碎石步道（`PARK_GRAVEL_PATH`，宽 `2.6m`） | 东侧山坡步道与南普陀外缘静谧园路，配 `Z=0` 落地侧裙与端封 |
| **`0.120m`** | **化学湖（`化学湖`）** 深青灰板岩池底 | 高出原生地形 `12cm`，位于石砌护岸内侧，与水面拉开 `18cm` 真实纵深 |
| **`0.145m`** | 次级支路柏油路面（`ASPHALT_COLLECTOR`，宽 `3.6–5.0m`） | 低于南北主干道 `2.5cm`，在 T 型路口顺滑衔接入主路下方，配 `Z=0` 侧裙 |
| **`0.170m`** | 南北向校园主干道与校门大道（`ASPHALT_MAIN`，宽 `4.2–7.4m`） | 嘉庚西路、嘉庚东路、芙蓉东路→白城校门大道、演武东南大道、西村南岔；低于东西主干道 `2.5cm`，十字/丁字交汇零缝隙零闪烁 |
| **`0.195m`** | 东西向核心主干道与鲁迅广场环岛（`ASPHALT_MAIN`，宽 `4.4–7.6m`） | 思明南路校内段（贯通至大南校门）、群贤路（顺滑绕行嘉庚铜像广场南缘）、芙蓉路、鲁迅广场标准圆形环岛 |
| **`0.220m`** | 校园红陶砖步行道（`BRICK_WALKWAY`，宽 `2.2–3.0m`） | 含**芙蓉湖外围环湖红砖步道**（严格位于 U2 芙蓉湖凸包外 `+2.8..+6.0m`）与教学/体育区步行系统，配 `Z=0` 落地侧裙 |
| **`0.245m`** | 仪式感福建花岗岩广场与南滨海迎宾长廊（`GRANITE_PLAZA_*`） | 群贤广场（`0.220m`）、陈嘉庚铜像花岗岩圆环（`0.245m`，中心 `R<5.70m` 留空直坐 M1 铜像）、鲁迅广场外环、科艺/人类博物馆南岸广场、西区广场、三家村广场、南侧 `832m×7.4m` 滨海迎宾步道，全部配外轮廓花岗岩落地立缘 |
| **`0.00..0.325m`** | 主干道花岗岩路缘石（`GRANITE_CURB_WALL`，宽 `0.36m`） | 高出柏油路面 `13cm`，自动避让路口、建筑（`≥1.0m`）、铜像前场及三大校门区域 |
| **`0.300m`** | **化学湖静态水面（`XMUCampusBase_Wtr.fbx`）** | **独立零材质网格（`0 materials`）**，全解析 `+Z` 向上法线，边沿深入石砌护岸 `0.22m` 杜绝岸线漏缝 |
| **`0.00..0.460m`** | 化学湖石砌护岸与花岗岩压顶石 + 环湖石材亲水步道 | 完整保留 OSM `w156166000` 有机湖岸形态，高出水面 `16cm`，距化学楼、图书馆 `≥1.0m` 净距 |
| **`0.00..0.680m`** | 鲁迅广场中心绿岛与校园精致灌木花池 | 浅花岗岩池沿（`0.38m`）+ 亚热带灌木/三角梅地被冠层（`0.66–0.68m`），仅布设于开阔绿地口袋 |
| **`0.00..1.380m`** | 厦大传统花岗岩基座+闽南红砖校园低矮围墙 + 四角校界花岗岩方墩 | 南侧退居 `7.4m` 滨海长廊内侧（`Y = -360.2m`），配 `16m` 间距方墩与四角精确边界方墩（锁死 `832×736m` 外框） |

### 2.1 六大固定位升级槽位（U1–U6）洁净预留策略
- **U1 三大校门（大南 / 西村 / 白城）**：主干柏油大道居中直穿门廊中心线，三大校门 `24m × 11m` 范围内严格零路缘石、零围墙、零花池。
- **U2 颂恩楼群 + 芙蓉湖**：嘉庚一~五号楼及芙蓉湖完整凸包（含北侧湖心半岛）均为平坦洁净 `Z = 0.000m` 公园大草坪，外围由嘉庚西/东大道与芙蓉湖外环红砖步道优雅围合，初版呈现大气中轴绿地，升级后无缝落湖起楼。
- **U3 体育建筑群（明培 / 游泳馆 / 演武场+东主席台 / 上弦场+北看台）**：四处体育场馆及双看台全区严格留白为平坦 `Z = 0.000m` 草坪，外围由校园主干道与红砖步道清晰界定。
- **U4 厦门大学图书馆**：梯形馆址四周被思明南路、嘉庚西路、南强支路与化学湖环道整齐框定，内部零障碍。
- **U5 建南大会堂四楼群**：成义、南安、建南大会堂、南光四栋半圆形建筑轮廓严格零穿插，北侧与东西侧步道顺滑贴合。
- **U6 南普陀寺建筑群（西北角 11 处）**：思明南路以北整个西北角古刹园林区严格保持 `Z = 0.000m` 平坦草坪（东侧以静谧碎石园路优雅区隔），零围墙、零水体、零路缘石。

---

## 3. 2048×2048 5-Map CS2 PBR 地表贴图图集规范

全部 5 张贴图严格遵守 CS2 `v1.7.0f1` 管线规范：
- **`XMUCampusBase_Emissive.png`**：**100% 纯黑 `(0, 0, 0)`（`max == 0`）**，彻底杜绝 CS2 `v1.7.0f1` 静态/建筑资产导入后触发 `DecorativeLight` 日间常亮过曝。
- **`XMUCampusBase_MaskMap.png`**：`R=Metallic`、`G=Coat`、**`B=0`（严格全黑）**、`A=Glossiness (1-Roughness)`。
- **`XMUCampusBase_ControlMask.png`**：`RGB=0`；开阔草坪/道路/广场/步道 `SnowRemove=0`（支持冬季自然积雪），仅化学湖水下板岩池底 `SnowRemove=255`。
- **`XMUCampusBase_Normal.png`**：由 11 个分区各自独立的程序化高度场实时计算 OpenGL `+Y` 法线（分区边缘零串扰）。
- **防平铺设计**：草坪分区采用 `1024×1024` 环面周期性多尺度 FBM（`scipy.ndimage.gaussian_filter(..., mode="wrap")`）配合 `12×10` 网格镜像无缝平铺，高空俯瞰 832m 无任何塑料感或棋盘接缝。

| 序号 | 分区键名 | UV 范围 `(U, V)` | 分辨率 | 材质与 PBR 标定 |
| :-: | :--- | :---: | :---: | :--- |
| 1 | `CAMPUS_TURF_GRASS` | `U[0.00..0.50], V[0.50..1.00]` | `1024×1024` | 福建亚热带百慕大校园草坪（自然橄榄翠绿 `RGB ~85,114,63`，`Gloss=16..38`，无接缝周期噪点） |
| 2 | `ASPHALT_MAIN` | `U[0.50..0.75], V[0.50..1.00]` | `512×1024` | 主干道风化深灰柏油路面（含浅石排水边沟、白边线、暖金虚中线与胎迹磨损，`Gloss=26..68`） |
| 3 | `ASPHALT_COLLECTOR` | `U[0.75..1.00], V[0.50..1.00]` | `512×1024` | 校园次级支路沥青（无中黄线、柔和边沟与细边线，`Gloss=24..58`） |
| 4 | `GRANITE_PLAZA_GRID` | `U[0.00..0.25], V[0.25..0.50]` | `512×512` | 福建浅灰白细麻面花岗岩方砖广场铺装（黑云母斑点 + 凹缝法线，`Gloss=68`） |
| 5 | `GRANITE_PLAZA_CEREMONIAL` | `U[0.25..0.50], V[0.25..0.50]` | `512×512` | 连续带状仪式花岗岩长廊铺装（上下深灰石饰边条，无缝沿长廊延伸，`Gloss=72..80`） |
| 6 | `BRICK_WALKWAY` | `U[0.50..0.75], V[0.25..0.50]` | `512×512` | 厦大经典红赭陶土步行道拼花砖（两侧配浅花岗岩道牙边条，`Gloss=46..62`） |
| 7 | `PARK_GRAVEL_PATH` | `U[0.75..1.00], V[0.25..0.50]` | `512×512` | 暖米黄风化花岗岩碎石园路（颗粒凹凸法线，`Gloss=30`） |
| 8 | `GRANITE_CURB_WALL` | `U[0.00..0.25], V[0.00..0.25]` | `512×512` | 整琢福建花岗岩路缘石、湖岸压顶与围墙基座/方墩（`Gloss=58`） |
| 9 | `WALL_BRICK_PANEL` | `U[0.25..0.50], V[0.00..0.25]` | `512×512` | 闽南暖红烧结砖校园低矮围墙墙身（`Gloss=42`） |
| 10 | `POND_SLATE_LINER` | `U[0.50..0.75], V[0.00..0.25]` | `512×512` | 化学湖深青灰天然板岩池底衬层（`Gloss=110`，`SnowRemove=255`） |
| 11 | `SHRUB_GROUNDCOVER` | `U[0.75..1.00], V[0.00..0.25]` | `512×512` | 亚热带修剪绿篱与灌木地被（点缀细微凤凰花/三角梅绯红花星，`Gloss=34`） |

---

## 4. 实测网格指标、校验与 Cycles 背面剔除视觉 QA

### 4.1 自动化构建与零重叠实测数据
| 网格资产 | 顶点数 | 面数 | 占比 / 限制 | 材质槽 | 实测包围盒 `(W × D × Z)` | 异常 / 建筑重叠 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`XMUCampusBase.fbx` (LOD0)** | **`31,658`** | **`16,545`** | `< 40,000` 顶点 ✅ | `1` (`XMUCampusBase`) | `832.00m × 736.00m × [0.0000..1.380]m` | `0` 异常 / **`0` 低矮水平面(`<0.10m`)** / **`0` 建筑重叠** |
| **`XMUCampusBase_Wtr.fbx`** | **`30`** | **`28`** | 化学湖静态水面 ✅ | **`0`**（严格零材质） | 化学湖岸内 `Z = 0.300m` | `+Z` 向上法线，岸线零漏缝 |
| **`XMUCampusBase_LOD1.fbx`** | **`8,702`** | **`3,158`** | **`19.1%`** (`< 48%`) ✅ | `1` (`XMUCampusBase`) | `832.00m × 736.00m × [0.0000..1.040]m` | `0` 异常 / **`0` 低矮水平面(`<0.10m`)** |
| **`XMUCampusBase_LOD2.fbx`** | **`1,564`** | **`770`** | `< 1,500` 面 ✅ | `1` (`XMUCampusBase`) | `832.00m × 736.00m × [0.0000..1.020]m` | `0` 异常 / **`0` 低矮水平面(`<0.10m`)** |

- **`settings.json`**：已写入全部 10 条 `sharedAssets` 映射（`_LOD1_*` 与 `_LOD2_*` 共享 5 张 2K 主贴图）。
- **贴图校验**：`py 06_Scripts/pack_cs2_textures.py --validate --name XMUCampusBase --dir 04_ProjectFiles/XMUCampusBase` → **`0 error(s)`**；`emis_max == 0`，`mask_B_max == 0`。

### 4.2 Cycles 单面背面剔除 QA 预览清单（4/4 全部人工高清目视验收通过 ✅）
位于 `02_Blender_Models/P3_CampusBase/previews/`（均开启 `ShaderNodeNewGeometry.Backfacing -> Transparent BSDF`）：
1. `p3gnd_01_full_campus_topdown.png` — 全校 `832m × 736m` 正射俯视：草坪自然无重复平铺、主干道全线贯通无断头碎块、化学湖与鲁迅广场/群贤广场形态优美、南滨海长廊连续齐整。
2. `p3gnd_02_qunxian_west_plaza_closeup.png` — 群贤广场、陈嘉庚铜像花岗岩圆环、经济/化学西区广场与化学湖斜俯近景：零反面破洞、路缘石与石材护岸清晰立挺。
3. `p3gnd_03_south_front_and_east_aerial.png` — 南滨海主道路北望全校鸟瞰：滨海迎宾长廊、闽南红砖花岗岩低矮围墙与各大校门开口清晰典雅。
4. `p3gnd_04_blueprint_overlay_alignment_qa.png` — 叠加全部 193 栋蓝图体量 + 3 校门 + 铜像对齐验证图：直观证实 **0 道路/路缘石/围墙穿插建筑**，且 U1–U6 六大升级槽位全部对齐洁净平坦草坪。

---

## 5. 拟定双语本地化词条（供总协调合入 `05_UI_Localization/`）

### `en-US`
```json
{
  "Assets.NAME[XMUCampusBase]": "Xiamen University (Siming Campus)",
  "Assets.DESCRIPTION[XMUCampusBase]": "Founded in 1921 by patriotic overseas Chinese philanthropist Tan Kah Kee along Xiamen's southern coast, the iconic 104x92-cell Siming Campus replica integrates historic Jiageng-style heritage halls, tree-lined avenues, Qunxian Ceremonial Plaza, Lu Xun Roundabout, Chemical Lake, and a coastal granite promenade—with dedicated expandable campus grounds ready for modular landmark upgrades including the Three Gates, Songen Tower & Furong Lake, Sports Complex, Main Library, Jiannan Auditorium, and Nanputuo Temple."
}
```

### `zh-HANS`
```json
{
  "Assets.NAME[XMUCampusBase]": "厦门大学（思明校区）",
  "Assets.DESCRIPTION[XMUCampusBase]": "由爱国华侨领袖陈嘉庚先生于 1921 年创办的“中国最美大学”思明校区 104×92 格全校复刻主地块。融合百年嘉庚风格历史建筑群、思明南路与群贤/芙蓉林荫大道、群贤仪式广场、鲁迅广场环岛、化学湖及南侧滨海花岗岩迎宾长廊，并完整预留校门、颂恩楼与芙蓉湖、演武/上弦体育区、图书馆、建南大会堂及南普陀寺六大原位升级地块。"
}
```
