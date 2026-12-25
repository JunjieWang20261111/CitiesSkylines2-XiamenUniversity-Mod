# 厦门大学 CS2 全校复刻模组 — 项目交接与多智能体协作手册（HANDOFF · v4.1）

> **最后更新**：2026-12-25  
> **当前阶段**：**M1（`v0.1.0-m1`）、Phase 0（白模）、Phase 1（嘉庚 2K 零自发光 Trim Sheet + 8 套母版）、Phase 2（9 栋 Tier 1 英雄建筑 `c487372`）及 Phase 3（`v0.2.0-base` 全校 167 栋初版基础包 `XMUCampusBase.cok` `155.76 MB` 实机验收通过）均已全部完成并提交 Git**；下一步待对齐 **Phase 4–7（7 大升级扩展包）跨智能体并行方案与参考图清单** 后全面启动！  
> **适用读者**：后续接棒的单一智能体、多智能体并行团队（规划 / 建模 / 贴图 / 组装 / QA）及项目负责人。

---

## 1. 权威工作区、数据事实源与工具链

### 1.1 仓库与核心事实源（Single Source of Truth）
- **唯一权威 Git 仓库（纯英文路径）**：`E:\work\Cities Skylines 2\Mod Development\School\XMU`
  - **Git 分支**：`main`（已提交里程碑：`2bef3cf` `v0.1.0-m1`、`591da76` v4.0 蓝图基线、`9652188` Phase 0 白模、`037151b` Phase 1 八大母版、`c487372` Phase 2 9 栋英雄建筑、`v0.2.0-base` Phase 3 全校 167 栋初版基础包）
- **已废弃旧路径（禁止写入）**：`E:\work\城市天际线2\模组开发\学校\厦门大学`
- **全校测绘与 CS2 布局三大权威文件**：
  1. `01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg`（Astra V1.2，OSM WGS84 `aeqd` 1u = 1m，187 栋建筑已拆分群贤/嘉庚/南强/国光单体）
  2. `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`（**所有建模与坐标脚本的唯一机器可读事实源**，由 `06_Scripts/generate_campus_blueprint.py` 生成）
  3. `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.svg`（可视化工程蓝图，高清 PNG 预览见 `.gitignore` 的 `raw_refs/CS2_Campus_Blueprint_v4.png`）

### 1.2 本地工具链实测路径（全部就绪 ✅）
| 工具 | 路径 / 命令 | 版本 | 备注 |
| :--- | :--- | :--- | :--- |
| **Cities: Skylines II** | `F:\SteamLibrary\steamapps\common\Cities Skylines II` | `v1.7.0f1` | 纯资产 `.cok`，本地包目录 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\.packages\` |
| **Skyve for CS2** | 已安装 | `v1.4` | 用纯净开发 Playset 启动官方 Editor |
| **Blender** | `E:\Blender\blender.exe` | `v5.3.1` | 命令行无头建模、LOD 生成与背面剔除 Cycles QA |
| **Python** | `py`（`C:\Users\wjj\AppData\Local\Microsoft\WindowsApps\py.exe`） | `3.14.8` | 已装 Pillow 12.3.0 / NumPy 2.5.4（PowerShell 中统一用 `py`） |
| **Inkscape** | `E:\Inkscape\bin\inkscape.exe`（CLI 优先 `inkscape.com`） | `v1.4.4` | SVG 蓝图与菜单图标转 PNG |
| **ArmorPaint / PS 2026 / PureRef / Git** | `E:\ArmorPaint\` / `D:\PS2026\` / `E:\PureRef\` / `E:\Git for Windows\` | 已安装 | 贴图精修、参考看板与版本控制 |

---

## 2. 已锁定的 v4.0 全校复刻架构与关键参数

### 2.1 方案 2 紧凑全校总地块规格（已定案，0 冲突实测通过）
- **主地块尺寸**：**`104 × 92` CS2 格 = `832.0m × 736.0m`（`0.612 km²`）**，`X ∈ [-416, +416] m`，`Z ∈ [-368, +368] m`；
- **朝向与主接驳边**：全校地图逆时针旋转 `10°`，使**南侧大学路 / 环岛南路**成为 CS2 主接驳城市道路（`Front / +Z = +368m`），面向演武大桥与白城沙滩；
- **紧凑保真策略**：所有 Tier 1 / Tier 2 建筑、演武场、上弦场与芙蓉湖 **100% 保持 1:1 真实物理尺寸**，仅压缩外围北区（大南/凌峰/敬贤/凌云）与东区（勤业/芙蓉/石井/白城）冗余空地并做 SAT 碰撞松弛，实占 `X ∈ [-408.0, +408.0]`、`Z ∈ [-359.8, +357.2]`，**碰撞冲突 = `0`**。

### 2.2 初版基础包 + 7 大升级包划分与写实数值体系
| 包名 | 资产内部名 | CS2 类型 | 范围与实测数量 | 学生容量 | 造价 / 月维护 |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **初版基础包** | `XMUCampusBase` | `BuildingPrefab` (`104×92`) | 校园骨架 + **167 栋基础建筑**（10 栋 Tier 1 含群贤 5 栋 + 22 栋 Tier 2 + 8 套母版实例化 135 栋 Tier 3）+ 陈嘉庚铜像 | **10,000** | ₡3,500K / ₡220K |
| **升级 1：校门建筑** | `XMUGatesUpgrade` | `BuildingExtensionPrefab`（固定位） | 大南校门 `(-51.7, -203.0, -77.6°)` + 厦大西村校门 `(-390.0, +28.4, -72.4°)` + 厦大白城校门 `(+328.9, +340.0, 0°)` | `+0` | ₡180K / ₡6K |
| **升级 2：颂恩楼群** | `XMUSongenCluster` | `BuildingExtensionPrefab`（固定位） | 嘉庚一~五号楼（含 21 层**颂恩楼**）+ **芙蓉湖**（`173m×149m` `_Wtr` 静态水面） | **+4,500** | ₡1,600K / ₡85K |
| **升级 3：体育建筑** | `XMUSportsComplex` | `BuildingExtensionPrefab`（固定位） | 明培体育馆 + 王清明游泳馆 + **演武场**（蓝跑道 + **东侧主席台**）+ **上弦场**（北侧看台） | **+1,000** | ₡950K / ₡38K |
| **升级 4：图书馆** | `XMULibrary` | `BuildingExtensionPrefab`（固定位） | 厦门大学图书馆 `(-134.4, -158.8)`（`132m×97m`） | **+2,500** | ₡1,100K / ₡42K |
| **升级 5：建南大会堂楼群** | `XMUJiannanComplex` | `BuildingExtensionPrefab`（固定位） | 建南大会堂 + 成义楼 + 南安楼 + 南光楼（4 栋半圆环抱上弦场） | **+2,000** | ₡1,250K / ₡49K |
| **升级 6：南普陀寺建筑群** | `XMUNanputuoTemple` | `BuildingExtensionPrefab`（固定位） | 大南校门西北侧：放生池(`_Wtr`) + 东西双万寿塔 + 天王殿 + 大雄宝殿 + 大悲殿 + 藏经阁与东西厢房（11 处） | `+0` | ₡1,400K / ₡25K |
| **升级 7：世茂双子塔** | `XMUShimaoTwinTowers` | `Sub-Building`（自由指定位置） | 300m 厦门世茂海峡大厦，玩家点击升级后自由摆放于校外西南海滨 | `+0` | ₡2,800K / ₡65K |
| **满级总计** | — | — | **193 处校园与古刹地物 + 3 校门 + 铜像 + 双子塔** | **20,000** | ₡12,780K / ₡530K |

### 2.3 核心地标 CS2 锁定坐标速查（摘自 `CS2_Campus_Blueprint_v4.json`）
| 归属 | 地物名称 | CS2 `(X, Z)` m | 尺寸 `L×W` m | 旋转角 `Rot_Y` |
| :--- | :--- | :---: | :---: | :---: |
| Base (M1✅) | 群贤楼 / 陈嘉庚铜像 | `(-207.0, +45.7)` / `(-216.3, +78.5)` | `76.5×30.2` / 坛径 `11m` | `+16.0°` |
| Base (T1) | 囊萤 / 同安 / 集美 / 映雪 | `(-352.5,+11.4)` / `(-285.4,+27.2)` / `(-129.4,+70.7)` / `(-65.5,+93.9)` | `~50–54 × 14–18` | `+15.1°~+16.5°` |
| Base (T1) | 科学艺术中心 / 经济学院 / 化学楼 | `(+38.7,+101.6)` / `(-334.5,-177.5)` / `(-261.1,-93.0)` | `105×65` / `119×69` / `147×60` | `+14°` / `-11°` / `-10°` |
| U1 校门 | 大南 / 西村 / 白城 | `(-51.7,-203.0)` / `(-390.0,+28.4)` / `(+328.9,+340.0)` | 门廊定制（垂直跨接思明南路/演武路/环岛南路） | `-77.6°` / `-72.4°` / `0°` |
| U2 颂恩 | 颂恩楼(嘉庚三) / 芙蓉湖(`_Wtr`) | `(-64.8, -36.4)` / `(+89.0, +6.0)` | `34.0×30.1` / `173.3×148.8` | `+13.0°` / `-6.7°` |
| U3 体育 | 明培 / 游泳馆 / 演武场 / 上弦场 | `(-346.6,+94.4)` / `(-368.6,+178.1)` / `(-183.4,+190.7)` / `(+50.3,+314.2)` | `56×51` / `66×46` / `178×94` / `170×85` | `-74°`/`-69°`/`-74°`/`+1°` |
| U4 图书馆 | 厦门大学图书馆 | `(-134.4, -158.8)` | `131.7×96.5` | `+11.6°` |
| U5 建南 | 建南大会堂 / 成义 / 南安 / 南光 | `(+50.7,+222.3)` / `(-124.0,+309.1)` / `(-41.6,+249.6)` / `(+143.0,+239.1)` | `68×52` / `~71×30` | `-89°`/`-44°`/`-23°`/`+6.5°` |
| U6 南普陀 | 大雄宝殿 / 放生池 / 东西双万寿塔 | 位于大南校门西北空余区 `X∈[-300,-120], Z∈[-360,-220]` | 11 处殿宇+双塔+放生池 | 与思明南路平行对齐 |

---

## 3. 已完成成果清单（M1 `v0.1.0-m1` + 蓝图基线）

1. **M1 群贤楼 + 陈嘉庚铜像（已实机验收，100% 复用到 v4.0 基础包）**：
   - `07_Build_Releases/M1_v0.1.0/XMUQunxianHall.cok`（`19.78 MB`，SHA-256 `F2D27249E4739A05CDE7954414264439B7FE6888006C0FAACFE12BED35CE11A2`）；
   - `XMUQunxianHall`（LOD0 `9,492` → LOD1 `4,330` → LOD2 `598` 面 + `_Win` + 2K 5 贴图 + `settings.json`）；
   - `XMUTanKahKeeStatue`（LOD0 `14,628` → LOD1 `3,272` → LOD2 `246` 面 + Cycles AO 烘焙 + 2K 5 贴图）。
   - 复现命令见 [README.md](./README.md)。
2. **Phase 0 全校白模与 v4.1 蓝图（已实机验收满意，`9652188`）**：
   - Astra V1.2 地图已并入 `01_Reference_Design/Campus_Master_Map/`，`CS2_Campus_Blueprint_v4.json/.svg` 锁死 `104×92` 地块（193 处实体 + 3 校门 + 铜像，`0` 冲突）；
   - `XMUCampusMassing` 已通过 CS2 编辑器实机验证（含大南校门 `-77.6°` 修正、演武场东侧主席台与南普陀寺升级槽位）。
3. **Phase 1 嘉庚共享材质库与 Tier 3 八大母版库（已通过实机抽检保存，`037151b`）**：
   - 主材质源：`03_Texture_Sources/Base_Kits/XMUJiagengTrim_*.png`（2048×2048 5 贴图，13 大嘉庚建筑材质区 + OpenGL 法线）；
   - 8 套 CS2 资产目录：`04_ProjectFiles/XMUKit{AcademicComplexL,AcademicHallM,CampusBlockM,DormBarL,DormBarM,DormBarS,PavilionS,VillaXS}/`（全部含 LOD0 + `_Win` + LOD1 + LOD2 + `settings.json` + 1K 超采样 5 贴图，`pack_cs2_textures.py --validate` 8/8 PASS）；
   - 规格书与 QA 图：`01_Reference_Design/P1_Tier3_Kits_Spec.md`、`02_Blender_Models/Base_Kits/previews/p1_01_all_8_kits_front.png` & `p1_02_all_8_kits_rear_lods.png`；双语本地化已同步至 `05_UI_Localization/`。
4. **Phase 2 初版基础包 9 栋 Tier 1 英雄建筑精雕（4 路多智能体并行完成，9/9 校验 `0 error(s)` + 全量 Cycles 背面剔除主控复审通过）**：
   - 全部 9 套资产均具备 2048×2048 5 贴图、LOD0（单材质）+ 零材质 `_Win.fbx`（部分含 `_Gls.fbx`）+ LOD1（<50% 面）+ LOD2（<250 面）+ `settings.json` `sharedAssets` + 双语本地化，并记录了 Phase 3 总装精确 OBB 坐标与朝向：
     | 通道 | 资产内部名 | 中文名 | 实测尺寸 `(W×D×H)` | LOD0 面 / 顶点 | LOD1 / LOD2 面 | Phase 3 总装定位 `(X, Z, Rot_Y)` | 规格书 |
     | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
     | 2A | `XMUNangyingHall` | 囊萤楼 | `54.83×19.45×14.91m` | `7,107 / 11,371` | `1,737 / 89` | `(-352.5, +11.4, +15.1°)` | `P2A_QunxianWings_Spec.md` |
     | 2A | `XMUTonganHall` | 同安楼 | `62.84×17.13×15.42m` | `5,722 / 7,785` | `1,527 / 66` | `(-285.4, +27.2, +16.3°)` | `P2A_QunxianWings_Spec.md` |
     | 2A | `XMUJimeiHall` | 集美楼（鲁迅纪念馆） | `62.04×17.13×15.42m` | `5,722 / 7,785` | `1,527 / 66` | `(-129.4, +70.7, +15.5°)` | `P2A_QunxianWings_Spec.md` |
     | 2A | `XMUYingxueHall` | 映雪楼 | `54.53×18.13×14.91m` | `6,992 / 10,486` | `1,682 / 89` | `(-65.5, +93.9, +16.5°)` | `P2A_QunxianWings_Spec.md` |
     | 2B-1 | `XMUScienceArtCenter` | 科学艺术中心（恩明楼） | `105.10×64.83×25.35m` | `8,424 / 8,280` | `1,455 / 170` | `(+43.8, +107.2, +14.0°)` *(相对质心 `+5.13, +5.55`)* | `P2B_ScienceArt_Museum_Spec.md` |
     | 2B-1 | `XMUAnthropologyMuseum` | 人类博物馆（博学楼） | `50.45×19.85×15.94m` | `3,837 / 5,797` | `982 / 77` | `(+81.4, +150.7, +172.1°)` *(`-7.9°+180°` 门廊朝北)* | `P2B_ScienceArt_Museum_Spec.md` |
     | 2B-2 | `XMUSchoolOfEconomics` | 经济学院大楼 | `117.80×68.47×24.47m` | `6,106 / 12,680` | `2,309 / 88` | `(-333.52, -179.87, +10.7°)` *(精确 OBB)* | `P2B_SchoolOfEconomics_Spec.md` |
     | 2B-3 | `XMUChemistryBuilding` | 化学楼（化学化工学院） | `146.90×59.33×23.14m` | `12,442 / 18,034` | `780 / 82` | `(-266.50, -89.50, -10.4°)` *(精确 OBB)* | `P2B_Chemistry_Spec.md` |
     | 2B-3 | `XMUChemistryLectureHall` | 化学报告厅 | `48.00×48.40×14.51m` | `1,168 / 1,996` | `353 / 163` | `(-319.07, -37.53, +74.1°)` *(Unity Euler Y；大台阶朝东南)* | `P2B_Chemistry_Spec.md` |
5. **Phase 3 初版基础包全部资产与 167 栋全校合装验证（9 个新资产全量 `0 error(s)` + `emis_max = 0` + Cycles 全校合装预检通过）**：
   - **主地块骨架**：`XMUCampusBase`（`832×736m` = `104×92` 格，`31,658v / 16,545f` + 化学湖 `_Wtr.fbx` `28f` 零材质 + LOD1 `3,158f` + LOD2 `770f`，**已移除 `Z=0` 假草坪面片防地形 Z-Fighting，全部硬质铺装抬升至 `0.12–0.245m` 配落地侧裙，全 LOD 实测 `low_horiz(<0.10m)=0`**，`0` 路压楼，6 大升级绿地完整平整预留）；
   - **4 组 Tier 2 半定制片区群（22 栋，全原点 `(0,0,0)`，全部基于 Astra 43 张实景/航拍/卫星图校准）**：
     - `XMUTier2WestAcademic`（6 栋：卢嘉锡/亦玄/群贤二/同安二/集美二/基金，`25,049v / 9,819f` + `_Win` `572f`）；
     - `XMUTier2NanqiangCore`（5 栋：南强三排绿屋顶/自钦/逸夫，`16,488v / 4,172f` + `_Win` `577f`）；
     - `XMUTier2NorthGuoguang`（6 栋：国光 1-3/克立/建文/科学，`11,102v / 5,612f` + `_Win` `855f`）；
     - `XMUTier2CanteensFurong`（5 栋：芙蓉三五连绿瓦顶/勤业椭圆绿瓦/芙蓉/南光/东苑餐厅，`26,320v / 6,672f` + `_Win` `670f`）；
   - **4 组 Tier 3 片区群（135 栋，全原点 `(0,0,0)`，`0` 碰撞、`0` 越界）**：`XMUTier3North`（48 栋）、`XMUTier3CoreEast`（27 栋）、`XMUTier3FurongShijing`（40 栋）、`XMUTier3NanguangBaicheng`（20 栋），合计 `6,768` 面原生 `_Win`；
   - **全校总装与实机验收（`v0.2.0-base` ✅）**：`06_Scripts/verify_p3_full_campus_assembly.py` 与 `06_Scripts/apply_p3_campus_base_prefab.py`（全自动 OdinSerializer `.Prefab` 总装）已完成 19 项厦大资产 + 8 处生成点 + 7 段隐形步道精准合装；M1 `XMUQunxianHall`、`XMUTanKahKeeStatue` 与 Phase 1 8 套 `XMUKit*` 全部同步清零 `emis_max = 0`（全库 28 正式资产 100% 零白天泛光）；实机导出 `07_Build_Releases/Base_v0.2.0/XMUCampusBase.cok`（`155.76 MB`，SHA-256 `0BD9AB67F1EC15D1F66FFF7EC91A0150278E444B61D942C644E689FAADC31115`）并完成游戏内实机验收。

---

## 4. CS2 实测排雷铁律（所有智能体必须严格遵守）

1. **命名铁律**：`04_ProjectFiles` 下**基础资产名绝对严禁包含下划线 `_`**（必须纯英文驼峰），否则引擎误判贴图后缀导致全黑/丢贴图。
2. **FBX 缩放与朝向**：Blender `1u = 1m`、正面朝 `-Y`；导出固定使用 `global_scale=1.0`、`apply_unit_scale=True`、`apply_scale_options='FBX_SCALE_NONE'`、`axis_forward='-Z'`、`axis_up='Y'`、`bake_space_transform=True`（参考 `build_m1_qunxian_detailed.py::export_cs2_fbx`）。**严禁 `FBX_SCALE_ALL`**。
3. **坐标系与 CS2 Unity 符号铁律（已直接从 CS2 `ImportedData/*.Prefab` 实测 `m_Bounds` 与 M1 `XMUQunxianHall.Prefab` 证实！）**：
   - Blender（右手 Z-Up）通过 `axis_forward='-Z', axis_up='Y'` 导出 FBX 导入 CS2 Unity（左手 Y-Up）时，顶点与放置坐标满足严格映射：**`Unity X = -Blender X`（面向北 `-Z` 时，西侧为 `+X`、东侧为 `-X`）、`Unity Y = +Blender Z`、`Unity Z = -Blender Y`（南侧临街为 `+Z`、北侧为 `-Z`）、`Unity Euler Y = -Blender RotZ`**。
   - 因此，凡在同一原点 `(0,0,0)` 烘培导出的整片区资产（`XMUCampusBase`、4 组 Tier 2、4 组 Tier 3 及未来 U1–U6 固定位升级包）互相对齐只需填 `(0, 0, 0)`；而独立建模的单体资产（11 栋英雄建筑、铜像）及 `ObjectSubNets` / `Pedestrian Spawn Location` 在 CS2 编辑器中必须按 `Unity X = -blueprint_cs2_x`、`Unity Z = +blueprint_cs2_z`、`Unity Euler Y = -blender_rot_z` 填写！1 格 = `8.0m`；单网格顶点 `< 65,535`，法线全朝外。
4. **材质槽与子网格**：主网格仅 1 个同名材质；`_Win`（视差窗）、`_Gls`（双面透明玻璃）、`_Wtr`（静态水面）**严禁挂材质**；LOD1/2 通过 `settings.json` 的 `sharedAssets` 共享主贴图。
5. **5 贴图规范**：`_BaseColor`(RGBA)、`_Normal`(OpenGL `+Y`)、`_MaskMap`(R金属/G清漆/B黑/A光滑度 `1-Roughness`)、`_ControlMask`(RGB染色/A除雪 `255`=不积雪)、`_Emissive`(RGB)。每次修改贴图后必跑 `py 06_Scripts/pack_cs2_textures.py --validate`。
6. **⚠️ CS2 实机灯光与昼夜铁律（Phase 2 实机排查血泪经验，后续所有阶段强制遵守）**：
   - CS2 `v1.7.0f1` 资产导入器在识别到 `_Emissive.png` 后，会自动给 `RenderPrefab` 写入 `EmissiveProperties.SingleLights[0]` 的默认 **`Purpose = DecorativeLight (34)`（Static Object 白天 24 小时常亮不熄灭！）** 与 **`Intensity = 5.0`（500% HDR 泛光，会把牌匾和墙面直接过曝成刺眼白黄块！）**。
   - **唯一正确做法**：对于作为 `Static Object` 导入的校园子建筑，**`_Emissive.png` 必须保持纯黑 `(0, 0, 0)`（`max == 0`）**，严禁往牌匾、墙体、柱廊或玻璃背板上刷自发光像素；**全部窗户、玻璃大堂、门廊玻璃门与楼梯间玻璃统一放入原生零材质 `_Win.fbx` 子网格**，由引擎自动实现**白天 100% 熄灭、夜晚自然亮起温暖室内灯光**。如需给个别地标外立面补夜间景观洗墙灯，在 Phase 3 总装 `XMUCampusBase` 时统一在编辑器挂接 CS2 原生夜间物理光源。
7. **编辑器避坑**：主建筑以 `Existing Prefab in Project` 继承原版 `University01`；务必用垃圾桶删掉原版继承来的 **`BuildingTerraformOverride`**（避免原版 `40×28` 异形整平偏移导致 `104×92` 地块边缘起伏）；`ObjectSubAreas.ParentMeshes` 必须保持 `0`；`ObjectSubNets` 贝塞尔控制柄不重合且交汇 `Node Index` 一致；覆写导入（尤其是增减子网格时）前先彻底关闭 CS2 并按需清理 `ImportedData\...\<AssetName>`；`AccessType = Front` 不要给大学加 `Car Spawn Location`。
8. **⚠️ CS2 超大地块防地形 Z-Fighting 铁律（Phase 3 实机排查新增，U2 芙蓉湖 / U3 演武与上弦体育场 / U6 南普陀放生池必须强制遵守）**：
   - **绝对禁止在 `Z = 0.000m` 铺设大面积假草坪或水平地皮面片**——CS2 原生地形位于 `Y = 0.000m` 且大跨度存在 `±2–8cm` 地形 LOD 起伏，共面铺片必然导致剧烈“闪来闪去”（Z-Fighting）。
   - **所有硬质地表（道路、广场、跑道、绿茵场、水池池底）的向上水平面必须抬高至 `Z ≥ 0.120m`（层间差 `≥ 2.5cm`）**，并沿外边界补齐垂落至 `Z = 0.000m` 的落地侧裙/路缘石；开放草坪统一交由 CS2 原生地表草皮（或原生 `SubArea` 贴花）呈现，实现零闪烁、无缝匹配季节换色与冬季积雪！

---

## 5. 多智能体并行协作规约与下一步行动清单

### 5.1 角色分工与文件所有权防线
| 角色 | 负责范围 | 独占写入目录 |
| :--- | :--- | :--- |
| **Coordinator（总协调）** | 维护总规划/交接文档、更新蓝图、统筹 `XMUCampusBase` 总装坐标、Git 提交与发版 | `XMU_Mod_Master_Plan.md`、`HANDOFF.md`、`README.md`、`.gitignore`、`07_Build_Releases/` |
| **Kit & Trim Agent（共享母版与材质）** | 制作嘉庚公共 Trim Sheet 5 贴图 + **Tier 3 8 套标准化母版**（含 LOD1/2 与 `_Win`） | `02_Blender_Models/Base_Kits/`、`03_Texture_Sources/Base_Kits/`、`04_ProjectFiles/XMUKit*`、`06_Scripts/build_base_kits*.py` |
| **Hero Modeling Agents（可多路并行）** | 按片区/升级包分别精雕 Tier 1 & Tier 2 建筑与 6 大升级包（每个 Agent 仅限负责自己指派的 1 个包或片区） | 各自独立的 `02_Blender_Models/<Pack>/`、`03_Texture_Sources/<Pack>/`、`04_ProjectFiles/<AssetName>/`、`06_Scripts/build_<pack>*.py` |
| **QA & Assembly Agent（质检与组装）** | 跑 `pack_cs2_textures.py --validate`、背面剔除 Cycles QA 渲染、编写 CS2 编辑器自动填表指南与实机清单 | `02_Blender_Models/*/previews/`、`01_Reference_Design/*_Assembly_Guide.md` |

### 5.2 强制验收门禁（Done Definition）
任一资产交付前必须同时满足：
- [ ] 严格按 `CS2_Campus_Blueprint_v4.json` 对应 `id` 的 `(length_m, width_m)` 与朝向基准建模；
- [ ] `py 06_Scripts/pack_cs2_textures.py --validate --name <AssetName> --dir 04_ProjectFiles/<AssetName>` 全项 PASS；
- [ ] Blender Cycles **开启背面剔除（Backface Culling）** 的多视角 QA 图目视核验无破面、无黑面、无 UV 拉伸；
- [ ] LOD1（<50% 面数）与 LOD2（远景剪影）通过 `settings.json` 共享贴图；
- [ ] 中英双语词条已补充至 `05_UI_Localization/`。

### 5.3 立即可执行的下一步（Next Actions）
1. **用户在 CS2 编辑器中按 [XMUCampusBase_CS2_Assembly_Guide.md](./01_Reference_Design/XMUCampusBase_CS2_Assembly_Guide.md) 导入 9 个 Phase 3 新资产并合装打包 `XMUCampusBase`（`v0.2.0-base` `.cok`）**，在沙盒模式验收 167 栋全校昼夜效果、10,000 学生招生与零报错（验收满意后提交 Phase 3 Git 里程碑并打 `v0.2.0-base` 标签）。
2. **启动 Phase 4（升级 1 校门建筑群 `XMUGatesUpgrade` + 升级 4 图书馆 `XMULibrary`）**：
   - 先提供大南/西村/白城三校门与厦门大学图书馆的实景参考图清单供 Astra 补图，再双路并行精雕固定位 `BuildingExtensionPrefab` 升级包。
3. **随后推进 Phase 5–7**：U2 颂恩楼群+芙蓉湖 (`_Wtr`)、U3 体育建筑群、U5 建南大会堂楼群、U6 南普陀寺古刹（固定位）及 U7 世茂双子塔（自由摆放 `Sub-Building`），完成 `v1.0.0` 满级 20,000 学生全校旗舰包！
