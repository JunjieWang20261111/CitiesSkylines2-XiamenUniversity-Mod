# 厦门大学（思明校区）初版基础包 `XMUCampusBase`（`104×92` · 167 栋全校合装）CS2 资产编辑器总装指南

> **适用版本**：Cities: Skylines II `v1.7.0f1` 官方资产编辑器（中文界面）  
> **资产源目录**：`E:\work\Cities Skylines 2\Mod Development\School\XMU\04_ProjectFiles`  
> **本地化源**：`05_UI_Localization/Localization_en-US.json` & `Localization_zh-HANS.json`  
> **全校 167 栋实景合装预检图**：`02_Blender_Models/P3_CampusBase/previews/p3_full_campus_01_aerial_south.png` & `p3_full_campus_03_topdown_alignment.png`（已用本表完全相同的 19 组坐标在 Blender 中反演验证 **0 穿模、0 越界、0 路压楼**！）

---

## 一、导入清单（共需新导入 9 个 Phase 3 资产；M1 与 Phase 2 的 11 个资产已保存直接复用！）

> **导入前准备**：若游戏处于运行状态且需刷新此前已导过的任何文件，请先彻底关闭 CS2 再启动官方编辑器（通过 Skyve 纯净开发 Playset）。

### 1. 先批量导入 8 个片区集群子资产（均选 **`Static Object` / `Prop`** 空模板并逐一「保存」）

| 序号 | 资产文件夹（`04_ProjectFiles/`） | 层级与楼栋数 | 预制预设 | 关键检验点 |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `XMUTier2WestAcademic` | Tier 2 西区与群贤后排（6 栋：卢嘉锡/亦玄/群贤二/同安二/集美二/基金） | `Static Object` | 牌匾清晰、白天 0 发光、夜晚 `_Win` 自动亮 |
| 2 | `XMUTier2NanqiangCore` | Tier 2 南强与中轴（5 栋：南强三排绿屋顶/自钦/逸夫） | `Static Object` | 绿屋顶、自钦双柱弧顶、逸夫红砖 |
| 3 | `XMUTier2NorthGuoguang` | Tier 2 北区国光理科（6 栋：国光1-3/克立/建文/科学） | `Static Object` | 建文飞鹤大拱门、克立楼折角塔、国光凸山花 |
| 4 | `XMUTier2CanteensFurong` | Tier 2 四大餐厅与芙蓉三（5 栋：芙蓉三/勤业/芙蓉/南光/东苑） | `Static Object` | 勤业椭圆绿瓦环、芙蓉三五连绿瓦顶、四餐厅红牌匾 |
| 5 | `XMUTier3North` | Tier 3 北区片区群（48 栋：大南/敬贤/凌云/凌峰） | `Static Object` | 原点 `(0,0,0)`、`emis_max = 0`、`_Win` 完整 |
| 6 | `XMUTier3CoreEast` | Tier 3 核心与勤业东区群（27 栋） | `Static Object` | 原点 `(0,0,0)`、`emis_max = 0`、`_Win` 完整 |
| 7 | `XMUTier3FurongShijing` | Tier 3 芙蓉与石井片区群（40 栋） | `Static Object` | 原点 `(0,0,0)`、`emis_max = 0`、`_Win` 完整 |
| 8 | `XMUTier3NanguangBaicheng` | Tier 3 南光与白城片区群（20 栋） | `Static Object` | 原点 `(0,0,0)`、`emis_max = 0`、`_Win` 完整 |

*(说明：M1 的 `XMUTanKahKeeStatue` 与 Phase 2 的全部 9 栋 Tier 1 英雄建筑均已保存为 `Static Object` 直接复用；M1 的 `XMUQunxianHall` 此前是带旧树木/长椅/铜像的 `BuildingPrefab`，建议将 `04_ProjectFiles/XMUQunxianHall` 以纯净 **`Static Object`** 另存一份静物副本如 `XMUQunxianHallProp` 挂载，避免重复带入旧铜像与旧草坪！)*

### 2. 再导入主地块骨架 **`XMUCampusBase`**（继承原版大学 **`University01`** 模板！）
- **资产文件夹**：`04_ProjectFiles/XMUCampusBase`（含防闪烁高程路网/广场/化学湖护岸/围墙 LOD0、LOD1、LOD2、化学湖 `_Wtr.fbx`、5 张 2K 零自发光 PBR 及 `settings.json`；**已彻底移除 `Z=0` 假草坪面片，由 CS2 原生地表草皮无缝呈现零闪烁草坪！**）
- **预制预设（Prefab Preset）**：切换为 **`Existing Prefab in Project`（现有项目中的预制）** → 模板搜索选择原版 **`University01`** → 点击 **导入（Import）**。
- **清理原模板残留（⚠️ 极其重要！）**：
  1. 选中 `XMUCampusBase`，清空原 `University01` 模板自带的旧 `OBJECT SUB OBJECTS`、`OBJECT SUB AREAS`、`OBJECT SUB NETS`；
  2. 用垃圾桶 **`🗑️`** 删除多余的 `OBJECT SUB LANES`（旧绿篱）、旧 `EFFECT SOURCE`（悬空旧灯光），以及 **`BuildingTerraformOverride`** 组件（原版 `University01` 的 `40×28` 异形整平偏移会导致 `104×92` 超大地块边缘不平或起伏，删掉它引擎即自动整平整个 `104×92` 矩形地块！）；
  3. 立即将 `BuildingPrefab` 中的 `Lot Width` 改为 **`104`**、`Lot Depth` 改为 **`92`**。

---

## 二、`XMUCampusBase` 核心大学数值配置（写实超大型大学 · 初版 10,000 学生）

| 组件（Inspector） | 参数项 | 推荐设定值 | 说明 |
| :--- | :--- | :---: | :--- |
| **BuildingPrefab** | `Lot Width`（东西格数） | **`104`**（`832m`） | 严格匹配方案 2 蓝图 `X ∈ [-416, +416]` |
| **BuildingPrefab** | `Lot Depth`（南北格数） | **`92`**（`736m`） | 严格匹配方案 2 蓝图 `Z ∈ [-368, +368]` |
| **BuildingPrefab** | `Access Type` | **`Front`** | 南侧大学路/环岛南路（`+Z = +368m`）接驳城市道路 |
| **BuildingPrefab** | `Meshes` | 仅保留 `XMUCampusBase Mesh` | 位置 `(0, 0, 0)`，旋转 `(0, 0, 0)` |
| **School** | `Student Capacity` | **`10000`** | 初版基础包容量（满级 7 升级后达 `20,000`） |
| **School** | `Level` | **`University`** | 高等教育最高层级 |
| **PlaceableObject** | `Construction Cost` | **`3500000`**（₡3,500,000） | 写实超大型全校基础包造价 |
| **ServiceConsumption** | `Upkeep` | **`220000`**（₡220,000/月） | 其余维护费分摊至 7 大升级包 |
| **Workplace** | `Workplaces` | **`850`** | 与 10,000 名在校生配比匹配 |
| **UIObject** | `Group` | **`Education`** | 教育与研究菜单 |
| **UIObject** | `Icon` | `05_UI_Localization/Icons/XMUQunxianHall_Icon_128.png` | 可先复用群贤楼校徽图标，后续可换全景图标 |

---

## 三、全校 167 栋建筑一键合装：`OBJECT SUB OBJECTS` 精确 19 条坐标表

> [!IMPORTANT]
> **零误差 CS2 Unity 左手系坐标与角度说明（已直接由 CS2 `ImportedData/*.Prefab` 实测 `m_Bounds` 与 M1 `XMUQunxianHall.Prefab` 交叉验算确认！）**：
> - CS2 导入 Blender FBX（`axis_forward='-Z', axis_up='Y'`）时自动执行左手系转换：**`Unity X = -Blender X`（向北俯视时西侧为 `+X`、东侧为 `-X`）、`Unity Z = -Blender Y`（南侧临路为 `+Z`、北侧为 `-Z`）、`Unity Euler Y = -Blender RotZ`**。
> - 所有 19 条子物体的 `Parent Mesh = -1`、`Probability = 100`。
> - **后 8 条（4 组 Tier 2 + 4 组 Tier 3，合计 157 栋楼）已随 FBX 同步变换，全部固定填 `Position = (0, 0, 0)`、`Rotation = (0, 0, 0)`**！
> - **前 11 条（英雄单体 + 陈嘉庚铜像）**：CS2 编辑器旋转框直接填 **`Rotation Y` 欧拉角**（若界面显示四元数则填右侧 **`Quaternion (0, qy, 0, qw)`**）。下表已按 CS2 Unity 左手系实测符号完成 100% 校准！

| # | Object Prefab（资产名） | `Position X` | `Position Y` | `Position Z` | `Rotation Y`（欧拉角°） | 对应四元数 `(x, y, z, w)` | 说明 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | **`XMUQunxianHallProp`** *(纯净 Static Object)* | **`+210.89`** | `0.0` | **`+59.28`** | **`+16.0`** | `(0, +0.13917, 0, 0.99027)` | 群贤楼（已补偿 M1 前沿原点，与同安/集美齐平） |
| **2** | **`XMUTanKahKeeStatue`** | **`+216.30`** | `0.0` | **`+78.50`** | **`+16.0`** | `(0, +0.13917, 0, 0.99027)` | 陈嘉庚铜像，正落群贤广场圆形花坛基座正中 |
| **3** | **`XMUNangyingHall`** | **`+352.50`** | `0.0` | **`+11.40`** | **`+15.1`** | `(0, +0.13139, 0, 0.99133)` | 囊萤楼（群贤楼群最西翼） |
| **4** | **`XMUTonganHall`** | **`+285.40`** | `0.0` | **`+27.20`** | **`+16.3`** | `(0, +0.14177, 0, 0.98990)` | 同安楼（群贤西邻） |
| **5** | **`XMUJimeiHall`** | **`+129.40`** | `0.0` | **`+70.70`** | **`+15.5`** | `(0, +0.13485, 0, 0.99087)` | 集美楼 / 鲁迅纪念馆（群贤东邻） |
| **6** | **`XMUYingxueHall`** | **`+65.50`** | `0.0` | **`+93.90`** | **`+16.5`** | `(0, +0.14349, 0, 0.98965)` | 映雪楼（群贤楼群最东翼） |
| **7** | **`XMUScienceArtCenter`** | **`-40.63`** | `0.0` | **`+106.56`** | **`+14.0`** | `(0, +0.12187, 0, 0.99255)` | 科学艺术中心 / 恩明楼（正门大台阶朝西对环岛） |
| **8** | **`XMUAnthropologyMuseum`** | **`-81.40`** | `0.0` | **`+150.70`** | **`+172.1`** | `(0, +0.99762, 0, 0.06889)` | 人类博物馆 / 博学楼（五拱门廊与铜炮朝北对科艺） |
| **9** | **`XMUSchoolOfEconomics`** | **`+333.52`** | `0.0` | **`-179.87`** | **`-10.7`** | `(0, -0.09324, 0, 0.99564)` | 经济学院大楼（西区西北地标，与广场严格对齐） |
| **10** | **`XMUChemistryBuilding`** | **`+266.50`** | `0.0` | **`-89.50`** | **`-10.4`** | `(0, -0.09063, 0, 0.99588)` | 化学楼 / 化学化工学院（紧邻化学湖西岸） |
| **11** | **`XMUChemistryLectureHall`** | **`+319.07`** | `0.0` | **`-37.53`** | **`-74.1`** | `(0, -0.60251, 0, 0.79811)` | 化学报告厅（五折板山花与大台阶朝东南正对广场） |
| **12** | **`XMUTier2WestAcademic`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 2 西区与群贤后排 6 栋（原点零偏移合装） |
| **13** | **`XMUTier2NanqiangCore`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 2 南强三排 + 自钦楼 + 逸夫楼 5 栋 |
| **14** | **`XMUTier2NorthGuoguang`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 2 国光 1-3 + 克立 + 建文 + 科学楼 6 栋 |
| **15** | **`XMUTier2CanteensFurong`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 2 芙蓉三 + 勤业/芙蓉/南光/东苑餐厅 5 栋 |
| **16** | **`XMUTier3North`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 3 北区 48 栋（大南/敬贤/凌云/凌峰） |
| **17** | **`XMUTier3CoreEast`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 3 核心/西区/勤业东区 27 栋 |
| **18** | **`XMUTier3FurongShijing`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 3 芙蓉/东苑/石井 40 栋 |
| **19** | **`XMUTier3NanguangBaicheng`** | **`0.0`** | `0.0` | **`0.0`** | **`0.0`** | `(0, 0, 0, 1)` | Tier 3 南光/白城 20 栋 |

> **可选校园原生绿化与夜间景观照明点缀（在编辑器里随手刷几排更出片！）**：
> - 沿着**群贤路、嘉庚路、芙蓉路与南侧迎宾长廊**点缀 CS2 原生 **`Palm`（棕榈）** 与 **`Oak / Linden`（榕树感阔叶乔木）**；
> - 如希望夜间群贤楼广场、人类博物馆门廊与科艺中心有真实暖光洗墙效果，可沿广场边缘放置 CS2 原生路灯（`Streetlight` 类 Prop）——原生路灯自动满足**白天 100% 熄灭、入夜自然点亮**！
> - **切勿在 6 大预留升级绿地上种树或放路灯**（大南/西村/白城三校门、颂恩五楼与芙蓉湖槽位、演武/上弦/明培/游泳馆体育区、图书馆、建南四楼、西北角南普陀寺）。

---

## 四、师生步行主干道与进出生成点（`OBJECT SUB NETS` + `Pedestrian Spawn Location`）

### 1. 隐形人行路网（`OBJECT SUB NETS`，全选 **`Invisible Pedestrian Path`**，`Parent Mesh = (-1, -1)`）

沿着 `XMUCampusBase` 实测沥青大道连通南侧城市道路（`Z = +368m`）直达鲁迅广场环岛、群贤广场、科艺中心与教学区：

| 段 | 路线 | `A`（起点） | `B`（控制柄 1） | `C`（控制柄 2） | `D`（终点） | `Node Index` |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 0 | 南侧大学路主口 → 鲁迅广场环岛 | `(+202, 0, 368)` | `(+145, 0, 290)` | `(+90, 0, 215)` | `(+42, 0, 142)` | `0, 1` |
| 1 | 鲁迅广场环岛 → 群贤广场铜像前 | `(+42, 0, 142)` | `(+100, 0, 122)` | `(+158, 0, 102)` | `(+214, 0, 86)` | `1, 2` |
| 2 | 鲁迅广场环岛 → 科艺中心大台阶前 | `(+42, 0, 142)` | `(+24, 0, 134)` | `(+10, 0, 128)` | `(+2, 0, 122)` | `1, 3` |
| 3 | 鲁迅广场环岛 → 芙蓉路东段（通往餐厅/宿舍区） | `(+42, 0, 142)` | `(-50, 0, 132)` | `(-135, 0, 118)` | `(-212, 0, 96)` | `1, 4` |
| 4 | 鲁迅广场环岛 → 嘉庚路北向（通往南强/北区） | `(+42, 0, 142)` | `(+26, 0, 25)` | `(+10, 0, -90)` | `(-8, 0, -198)` | `1, 5` |
| 5 | 群贤广场 → 群贤楼正门内 | `(+214, 0, 86)` | `(+213, 0, 76)` | `(+212, 0, 68)` | `(+211, 0, 60)` | `2, 6` |
| 6 | 白城校门南口 → 东区宿舍步道 | `(-329, 0, 368)` | `(-329, 0, 315)` | `(-329, 0, 265)` | `(-329, 0, 215)` | `7, 8` |

### 2. 师生进出生成点（`OBJECT SUB OBJECTS` 添加 `Pedestrian Spawn Location`）
- 群贤楼正门：`(+211.0, 0.0, 60.0)`
- 科学艺术中心入口：`(+2.0, 0.0, 122.0)`
- 人类博物馆入口：`(-81.4, 0.0, 138.0)`
- 化学楼 / 经济学院片区：`(+266.5, 0.0, -56.0)`、`(+333.5, 0.0, -142.0)`
- 东区餐厅广场：`(-212.0, 0.0, 96.0)`
- 南侧入口导流 `Pedestrian Access Location`：`(+202.0, 0.0, 366.0)` & `(-329.0, 0.0, 366.0)`
- *(保持 `Access Type = Front`，**不要添加 `Car Spawn Location`**。)*

---

## 五、双语本地化与 `v0.2.0-base` `.cok` 沙盒验收清单

### 1. 主资产 `XMUCampusBase` 双语本地化（可直接复制）
- **`en-US` Name**: `Xiamen University (Siming Campus)`
- **`en-US` Description**: `Founded in 1921 by patriotic overseas Chinese philanthropist Tan Kah Kee along Xiamen's southern coast, the iconic 104x92-cell Siming Campus replica integrates historic Jiageng-style heritage halls, tree-lined avenues, Qunxian Ceremonial Plaza, Lu Xun Roundabout, Chemical Lake, and a coastal granite promenade—with dedicated expandable campus grounds ready for modular landmark upgrades including the Three Gates, Songen Tower & Furong Lake, Sports Complex, Main Library, Jiannan Auditorium, and Nanputuo Temple.`
- **`zh-HANS` Name**: `厦门大学（思明校区）`
- **`zh-HANS` Description**: `由爱国华侨领袖陈嘉庚先生于 1921 年创办的“中国最美大学”思明校区 104×92 格全校复刻主地块。融合百年嘉庚风格历史建筑群、思明南路与群贤/芙蓉林荫大道、群贤仪式广场、鲁迅广场环岛、化学湖及南侧滨海花岗岩迎宾长廊，并完整预留校门、颂恩楼与芙蓉湖、演武/上弦体育区、图书馆、建南大会堂及南普陀寺六大原位升级地块。`

### 2. 打包与实机验收核对表
1. 在编辑器内选中 `XMUCampusBase` → 点击 **Save（保存）** → 点击 **Package / Share → Save Local Package** 导出 `XMUCampusBase.cok`（归档至 `07_Build_Releases/Base_v0.2.0/`）。
2. 进入沙盒存档验证：
   - [ ] `104×92` 地块平稳贴合南侧道路，全部 **167 栋建筑 + 铜像 + 化学湖 `_Wtr`** 完整就位，0 穿模、0 路压楼；
   - [ ] 白天（`15:00`）全部 167 栋建筑 **0 自发光过曝**，所有中英文牌匾清晰锐利；
   - [ ] 夜晚（`03:00`）全校数千扇原生 `_Win` 视差窗自然点亮，无任何刺眼白块；
   - [ ] 教育面板显示学生容量 `10,000`，通水通电后学生正常入校上课，帧率流畅；
   - [ ] 6 大升级预留草坪区（校门、颂恩+芙蓉湖、体育区、图书馆、建南、南普陀寺）规整空旷，随时可接 Phase 4–7 升级扩展；
   - [ ] `Player.log` 零本模组报错。
