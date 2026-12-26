# 厦门大学 CS2 全校复刻模组 — 跨智能体协作交接与技术契约手册（HANDOFF · v4.4 / v1.0.0 正式发版）

> **最后更新**：2026-12-26（`v1.0.0` 全校满级正式版已完成 CS2 `v1.7.0f1` 实机验收与 `250.67 MB` 单一自包含 `.cok` 统一打包归档！新增 `UniqueObject` 唯一建造、7 升级专属矢量图标、230 棵原生 CS2 棕榈树绿化、逸夫楼 Z-fighting 清除及世茂双子塔 LOD0/1/2 玻璃色温统一！）  
> **当前阶段**：✅ **全周期圆满完工（`v1.0.0` 已实机终验并归档 `07_Build_Releases/v1.0.0/XMU_Siming_Campus_v1.0.0.cok`，SHA-256 `E4894C2F6BAB89E36679C48C4691D9236E14918707CDC10B5F691142770A3408`，含 31 套顶层 Prefab、1,108 个包内条目、9 张 PNG 图标、44 份双语 `.loc`、`XMUCampusMassing` 已清退）**。  
> **适用读者**：**Astra**（Phase 4 & Phase 7 主力建造智能体）、**Antigravity**（总协调 + Phase 5 & Phase 6 主力建造智能体 + 终审与 Git 发布负责人）及后续 `v1.x` 维护者。

---

## 1. 权威工作区、数据事实源与本地工具链

### 1.1 仓库与核心事实源（Single Source of Truth）
- **唯一权威 Git 仓库（纯英文路径）**：`E:\work\Cities Skylines 2\Mod Development\School\XMU`
  - **Git 分支**：`main`（已提交里程碑：`2bef3cf` `v0.1.0-m1`、`591da76` v4.0 蓝图、`9652188` Phase 0 白模、`037151b` Phase 1 八大母版、`c487372` Phase 2 9 栋英雄建筑、`6d5f586` `v0.2.0-base` Phase 3 全校 167 栋初版基础包）
- **已废弃旧路径（禁止写入）**：`E:\work\城市天际线2\模组开发\学校\厦门大学`
- **全校测绘与 CS2 布局三大权威文件（只读，严禁私自篡改）**：
  1. `01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg`（Astra V1.2，OSM WGS84 `aeqd` 1u = 1m）
  2. `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`（**所有建模、坐标与防碰撞脚本的唯一机器可读事实源**）
  3. `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.svg`（可视化工程蓝图）

### 1.2 本地工具链实测路径（全部就绪 ✅）
| 工具 | 路径 / 命令 | 版本 | 备注 |
| :--- | :--- | :--- | :--- |
| **Cities: Skylines II** | `F:\SteamLibrary\steamapps\common\Cities Skylines II` | `v1.7.0f1` | 纯资产 `.cok`，零 C# 代码依赖 |
| **Blender** | `E:\Blender\blender.exe` | `v5.3.1` | 命令行无头建模、LOD 生成与背面剔除 Cycles QA（PowerShell 中用 `& "E:\Blender\blender.exe"`） |
| **Python** | `py`（`C:\Users\wjj\AppData\Local\Microsoft\WindowsApps\py.exe`） | `3.14.8` | 已装 Pillow 12.3.0 / NumPy 2.5.4 / SciPy（PowerShell 统一用 `py`） |
| **贴图校验器** | `py 06_Scripts/pack_cs2_textures.py --validate --name <Name> --dir 04_ProjectFiles/<Name>` | 项目内置 | 交付前必跑，强制 `0 error(s)` |
| **Inkscape / Git** | `E:\Inkscape\bin\inkscape.com` / `E:\Git for Windows\` | `v1.4.4` / `v2.56` | 图标与版本管理（**仅由 Antigravity 统一执行 Git 提交**） |

---

## 2. Phase 4–7 跨智能体 2+2 并行分工与严格文件所有权表

> [!IMPORTANT]
> **零冲突并行铁律（Antigravity 与 Astra 必须 100% 遵守）**：
> 1. 双方均在 `main` 同仓库工作，**绝对禁止写入不属于自己的独占目录**；
> 2. **公共文件锁定（Astra 只读禁写）**：`HANDOFF.md`、`README.md`、`XMU_Mod_Master_Plan.md`、`.gitignore`、`05_UI_Localization/Localization_*.json`、`07_Build_Releases/` 以及 Phase 0–3 已有资产与脚本——Astra 均**只读参考，严禁修改**，亦**不要执行 `git commit` / `git reset` / `git checkout`**；
> 3. **双语本地化合入方式**：每个升级包只需把自己的 `en-US` 与 `zh-HANS` 词条 JSON 写在各自的 `01_Reference_Design/P*_Spec.md` 末尾章节，由 Antigravity 在终审通过后统一合入 `05_UI_Localization/`！

### 2.1 7 大升级包分工与独占路径锁定表

| 阶段 | 负责方 | 升级包内部名（严禁含 `_`） | CS2 挂载类型 | 核心内容与蓝图槽位 | 独占写入目录与脚本前缀 |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **Phase 4** | **Astra** | **`XMUGatesUpgrade`** (U1) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 大南校门 `(-51.7,-203.0,-77.6°)` + 西村校门 `(-390.0,+28.4,-72.4°)` + 白城校门 `(+328.9,+340.0,0°)` | • `01_Reference_Design/P4_U1_Gates_Spec.md`<br>• `02_Blender_Models/P4_U1_Gates/`<br>• `03_Texture_Sources/P4_U1_Gates/`<br>• `04_ProjectFiles/XMUGatesUpgrade/`<br>• `06_Scripts/*_p4_u1_*.py` |
| **Phase 4** | **Astra** | **`XMULibrary`** (U4) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 厦门大学图书馆 `b-409154036` `(-134.4,-158.8,+11.6°)`，`131.7m×96.5m`（7 顶点梯形大单体） | • `01_Reference_Design/P4_U4_Library_Spec.md`<br>• `02_Blender_Models/P4_U4_Library/`<br>• `03_Texture_Sources/P4_U4_Library/`<br>• `04_ProjectFiles/XMULibrary/`<br>• `06_Scripts/*_p4_u4_*.py` |
| **Phase 5** | **Antigravity** | **`XMUSongenCluster`** (U2) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 嘉庚一~五号楼（含 21 层颂恩楼 `b-songen`）+ 芙蓉湖 `w177695044`（`173.3×148.8m` `_Wtr` 静态水面与驳岸） | • `01_Reference_Design/P5_U2_Songen_Spec.md`<br>• `02_Blender_Models/P5_U2_Songen/`<br>• `03_Texture_Sources/P5_U2_Songen/`<br>• `04_ProjectFiles/XMUSongen*/`<br>• `06_Scripts/*_p5_u2_*.py` |
| **Phase 6** | **Antigravity** | **`XMUSportsComplex`** (U3) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 明培体育馆 + 王清明游泳馆 + 演武场（蓝跑道+东主席台）+ 上弦场（北阶梯看台） | • `01_Reference_Design/P6_U3_Sports_Spec.md`<br>• `02_Blender_Models/P6_U3_Sports/`<br>• `03_Texture_Sources/P6_U3_Sports/`<br>• `04_ProjectFiles/XMUSports*/`<br>• `06_Scripts/*_p6_u3_*.py` |
| **Phase 6** | **Antigravity** | **`XMUJiannanComplex`** (U5) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 建南大会堂 + 成义楼 + 南安楼 + 南光楼（4 栋半圆嘉庚国宝群） | • `01_Reference_Design/P6_U5_Jiannan_Spec.md`<br>• `02_Blender_Models/P6_U5_Jiannan/`<br>• `03_Texture_Sources/P6_U5_Jiannan/`<br>• `04_ProjectFiles/XMUJiannan*/`<br>• `06_Scripts/*_p6_u5_*.py` |
| **Phase 7** | **Astra** | **`XMUNanputuoTemple`** (U6) | `BuildingExtensionPrefab`（固定位，原点 `0,0,0`） | 西北角南普陀寺 11 处（放生池 `_Wtr` + 东西双万寿塔 + 山门亭 + 天王殿 + 大雄宝殿 + 大悲殿 + 藏经阁 + 东西厢房） | • `01_Reference_Design/P7_U6_Nanputuo_Spec.md`<br>• `02_Blender_Models/P7_U6_Nanputuo/`<br>• `03_Texture_Sources/P7_U6_Nanputuo/`<br>• `04_ProjectFiles/XMUNanputuo*/`<br>• `06_Scripts/*_p7_u6_*.py` |
| **Phase 7** | **Astra** | **`XMUShimaoTwinTowers`** (U7) | `Sub-Building`（校外大半径自由摆放，自身中心为 `0,0,0`） | 300m 厦门世茂海峡大厦（双风帆幕墙超高层 + 底部商业裙楼 + 紧凑滨海广场底座） | • `01_Reference_Design/P7_U7_Shimao_Spec.md`<br>• `02_Blender_Models/P7_U7_Shimao/`<br>• `03_Texture_Sources/P7_U7_Shimao/`<br>• `04_ProjectFiles/XMUShimaoTwinTowers/`<br>• `06_Scripts/*_p7_u7_*.py` |

### 2.2 游戏平衡数值契约（满级 20,000 学生写实超大型大学）
| 包名 | 资产内部名 | 学生容量 | 建造成本 | 月维护费 | 核心定位 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Base（✅已发 `v0.2.0-base`）** | `XMUCampusBase` | `10,000` | ₡3,500K | ₡220K | 167 栋基础建筑 + 铜像 + 全校路网/化学湖 |
| **U1 校门群** | `XMUGatesUpgrade` | `+0` | ₡180K | ₡6K | 历史地标幸福度与三向校门入口美化 |
| **U2 颂恩楼群** | `XMUSongenCluster` | **`+4,500`** | ₡1,600K | ₡85K | 核心教学科研大幅扩容 + 芙蓉湖景观休闲 |
| **U3 体育建筑** | `XMUSportsComplex` | **`+1,000`** | ₡950K | ₡38K | 全市体育健康、休闲娱乐与校园活力 |
| **U4 图书馆** | `XMULibrary` | **`+2,500`** | ₡1,100K | ₡42K | 显著提升毕业率与科研效率 |
| **U5 建南大会堂** | `XMUJiannanComplex` | **`+2,000`** | ₡1,250K | ₡49K | 高阶学术礼堂、文化吸引力与毕业率加成 |
| **U6 南普陀寺** | `XMUNanputuoTemple` | `+0` | ₡1,400K | ₡25K | 千年古刹文旅地标，旅游吸引力与幸福度 |
| **U7 世茂双子塔** | `XMUShimaoTwinTowers` | `+0` | ₡2,800K | ₡65K | 300m 顶级滨海地标、商业地价与天际线 |

---

## 3. CS2 `v1.7.0f1` 实测排雷铁律（10 条红线，违者必退回返工！）

> 以下全部条款均经 Phase 0–3 在 CS2 `v1.7.0f1` 实机踩坑验证，**Astra 与 Antigravity 必须 100% 强制执行**！

1. **命名铁律**：`04_ProjectFiles/` 下**基础资产名绝对严禁包含下划线 `_`**（必须纯英文 PascalCase，如 `XMUGatesUpgrade`、`XMUNanputuoTemple`），否则 CS2 会误判下划线后的字段为贴图后缀导致全黑/丢贴图。
2. **FBX 缩放与导出参数铁律**：Blender 公制 `1u = 1m`；所有 FBX 导出**必须**与 [build_p3_campus_base.py](./06_Scripts/build_p3_campus_base.py) 完全一致：
   ```python
   bpy.ops.export_scene.fbx(
       filepath=str(filepath), use_selection=True, object_types={"MESH"},
       global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
       axis_forward="-Z", axis_up="Y", bake_space_transform=True,
       use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
       add_leaf_bones=False, bake_anim=False, path_mode="AUTO",
   )
   ```
   **绝对严禁使用 `FBX_SCALE_ALL`！**
3. **升级包坐标与原点铁律（经 CS2 `ImportedData/*.Prefab` 实测锁定！）**：
   - **U1–U6（6 个固定位 `BuildingExtensionPrefab`）**：**必须直接烘培到 `XMUCampusBase` 世界原点 `(0, 0, 0)`！** 即直接读取 `CS2_Campus_Blueprint_v4.json` 中每个建筑的 `poly_cs2` / `(cs2_x, cs2_z, rot_y_deg)`，以 **`Blender (x = cs2_x, y = -cs2_z, z = height)`** 在世界位置建模并导出（与 Phase 3 的 4 组 Tier 2 & 4 组 Tier 3 集群脚本完全同源，直接参考 [build_p3_t2_west.py](./06_Scripts/build_p3_t2_west.py) 与 [build_p3_campus_base.py](./06_Scripts/build_p3_campus_base.py)！）。
   - **严禁越界或侵入基础包已建成的路网与建筑**：
     - 所有 U1–U6 顶点必须落在 `X ∈ [-416.0, +416.0], Y ∈ [-368.0, +368.0]` 内，`Z_min = 0.000m`；
     - **U1 大南校门**：横跨思明南路（`(-51.7, -203.0)`，`rot = -77.6°`），主门洞净空宽度 `≥ 9.5m`、净高 `≥ 5.2m`，确保思明南路沥青大道居中无阻穿过；西村校门、白城校门同理，门柱落于路缘外侧，不得堵路或切入两侧已有围墙/楼栋；
     - **U4 图书馆**：严格贴合 `b-409154036` 7 顶点轮廓，西侧与已建成的化学湖（`w156166000`）及其环湖步道保持 `≥ 1.0m` 净距；
     - **U6 南普陀寺**：全部 11 处古建与放生池严格位于思明南路以北（南边界在 Blender `Y ≥ +254` 西端至 `Y ≥ +224` 东端，`X ∈ [-314, -132]`），严禁越过思明南路！
   - **U7（`XMUShimaoTwinTowers` 自由摆放 `Sub-Building`）**：以自身几何中心为 `(0, 0, 0)`，正面（滨海/西南主立面）朝 Blender `-Y`，底面齐平 `Z = 0.000m`，建议占地控制在 `160m × 112m`（`20×14` 格）或 `144m × 96m`（`18×12` 格）以内。
   - **CS2 Unity 符号备忘**：上述标准 FBX 导出入 CS2 Unity 后映射为 `(Unity X = -bx, Unity Y = +bz, Unity Z = -by)`、`Unity Euler Y = -Blender RotZ`。只要 U1–U6 均按 `Blender (x = cs2_x, y = -cs2_z)` 烘培到 `(0,0,0)`，就与 `XMUCampusBase` 天然 0.00m 精准重合！
4. **单网格顶点数上限与大包拆分协议**：
   - CS2 单个 FBX 主网格顶点数**严格 `< 65,535`**（工程红线建议 **`< 50,000` 顶点**，留足 Unity 导入按 UV/法线裂点后的余量，实测 Unity 导入后顶点数约为 Blender 的 `1.3–1.8×`！）。
   - 若多栋精模升级包（如 U2 颂恩 5 楼+芙蓉湖、U5 建南 4 楼、U6 南普陀 11 处、U7 300m 世茂双子塔）合并成单个 FBX 预计 Blender 顶点超过 `38,000`：
     - **标准拆分方案**：拆为 1 个主扩展网格 + 1–2 个同源 `(0,0,0)` 静态子资产（均无下划线！例如 `XMUNanputuoTemple` 主殿群 + `XMUNanputuoPagodas` 双塔厢房与放生池，或 `XMUSongenCluster` + `XMUFurongLake`），每个子资产配齐独立 2K 5 贴图 + `_Win`/`_Wtr` + LOD1/2 + `settings.json`，由 Antigravity 在合装脚本里按 `(0,0,0)` 自动挂入该升级包的 `ObjectSubObjects`！
5. **材质槽与特殊子网格（`_Win` / `_Gls`）铁律（⚠️ `v1.7.0f1` 实测禁用 `_Wtr.fbx`！）**：
   - 主网格（含 `_LOD1`、`_LOD2`）**仅限 1 个与资产同名的材质**；
   - `_Win.fbx`（视差发光窗）、`_Gls.fbx`（透明玻璃幕墙）**绝对严禁挂载任何材质（`len(obj.data.materials) == 0`）**；
   - **⚠️ 严禁再导出 `_Wtr.fbx`（实机铁律 #11）**：经 CS2 `v1.7.0f1` 编辑器 `.Surface` 实机抓包证实，官方导入器**并无 `_Wtr` 水面着色器**，会将 `_Wtr.fbx` 回退为普通不透明 `Default` 材质并直接贴上父资产 `_BaseColor.png`（导致芙蓉湖变草绿、放生池贴满牌匾字！）。**全项目水体统一改在主网格（LOD0/1/2）上使用专用高光泽 PBR 波纹水面 UV 区域**（`Metallic=14–20, Coat=245–248, B=0, Glossiness=246–248`, `SnowRemove=255`, 多尺度波纹 OpenGL 法线）。
   - LOD1（面数 `< 48%` LOD0）与 LOD2（远景剪影，单体 `< 300` 面 / 大群组 `< 1,500` 面）统一通过 `settings.json` 的 `sharedAssets` 共享主贴图。
6. **5 贴图 PBR 规范**：
   - 统一分辨率 **`2048 × 2048`**（严禁同资产内混用分辨率）：
     - `<Name>_BaseColor.png`（RGBA，`A = 255`）
     - `<Name>_Normal.png`（RGB，OpenGL `+Y` 法线，由程序化高度场计算）
     - `<Name>_MaskMap.png`（RGBA：`R = Metallic`、`G = Coat`、**`B = 0` 严格全黑**、`A = Glossiness = 1 - Roughness`）
     - `<Name>_ControlMask.png`（RGBA：`RGB = 0`、`A = SnowRemove`，`255` = 屋檐下/门廊内/水底不积雪，`0` = 室外屋顶与地面允许冬季积雪）
     - `<Name>_Emissive.png`（RGB，**强制全黑**，见第 7 条！）
7. **⚠️ CS2 `v1.7.0f1` 零自发光与昼夜灯光铁律**：
   - CS2 导入器默认给含非黑像素的 `_Emissive.png` 自动加 `Purpose = DecorativeLight (34)` + `Intensity = 5.0`（白天 24 小时常亮过曝成白块！）。
   - **强制要求**：全部升级包（U1–U7）的 **`_Emissive.png` 必须 100% 纯黑 `(0, 0, 0)`（`emis_max == 0`）**！
   - 全部窗户、玻璃大堂、门廊玻璃门与世茂双子塔夜间办公/酒店亮窗**全部使用零材质 `_Win.fbx` 子网格**（引擎自动白天 100% 熄灭、入夜自然亮灯）；牌匾字体靠高对比度 `_BaseColor` + 轻微深色阴刻投影 + 金属度实现白天清晰锐利（参考 [generate_m1_qunxian_textures.py](./06_Scripts/generate_m1_qunxian_textures.py)）。
8. **⚠️ CS2 超大地块防地形 Z-Fighting 铁律（水体、广场、跑道、庭院必守！）**：
   - **绝对禁止在 `Z = 0.000m` 铺设任何水平地皮/草皮/水面/广场面片！** 开放草坪一律留空由 CS2 原生地形呈现。
   - **所有硬质水平面必须抬升至 `Z ≥ 0.120m`（层间高差 `≥ 2.5cm`）并配垂直落地侧裙直抵 `Z = 0.000m`**，且自动化断言 **`low_horiz(< 0.10m) == 0` 且 `down_horiz == 0`**（覆盖 LOD0 / LOD1 / LOD2）：
     - **水池/湖泊（U2 芙蓉湖、U6 南普陀放生池）**：深青灰板岩池底 `Z = 0.120m` → `_Wtr.fbx` 静态水面 `Z = 0.300m`（比护岸内沿大 `0.22m` 嵌入石壁防漏缝）→ 花岗岩压顶护岸 `Z = 0.000..0.460m` → 环湖亲水步道 `Z = 0.245m`（配 `Z=0` 外裙边）。
     - **体育场（U3 演武场、上弦场）**：塑胶跑道 `Z = 0.145m` → 绿茵足球场 `Z = 0.175m` → 周边花岗岩平台 `Z = 0.220m`，全部外缘配 `Z = 0` 落地侧裙。
     - **庭院/广场石板（U1 校门前场、U4 图书馆台阶基座、U6 南普陀石板院落、U7 世茂裙楼广场）**：底层石板统一 `Z = 0.220–0.245m` 配 `Z = 0` 落地立缘，切勿把平坦石板贴在 `Z = 0.00–0.05m`！
9. **全校视觉色彩与材质统一标定表（防双智能体色偏！）**：
   为保证 Astra 与 Antigravity 产出在 `XMUCampusBase` 中无缝融合如出一人之手，嘉庚与闽南公共建筑请严格对齐以下 sRGB 基准区间（均来自 [generate_p1_jiageng_trimsheet.py](./06_Scripts/generate_p1_jiageng_trimsheet.py) 与 M1 群贤楼实测）：
   | 材质类别 | sRGB 基准主色 | Gloss (`MaskMap.A`) | Coat (`G`) | 备注 |
   | :--- | :---: | :---: | :---: | :--- |
   | 福建浅暖白花岗岩墙/条石 | `(210–226, 203–218, 188–204)` | `48–68` | `0` | 切忌纯白 `(255,255,255)`，防 CS2 阳光过曝 |
   | 精琢浅白花岗岩柱/檐口/拱券 | `(224–236, 218–230, 204–218)` | `68–76` | `0` | 门廊、窗套、校门石柱、万寿塔石身 |
   | 嘉庚经典橙红筒瓦（主屋顶） | `(174–192, 76–88, 48–58)` | `88–105` | `24–40` | 颂恩/建南/图书馆/南普陀厢房，忌荧光橘 |
   | 翠绿琉璃筒瓦（特殊古建/礼堂） | `(38–58, 114–136, 88–104)` | `145–165` | `135–155` | 仅用于实景明确为绿瓦的屋面 |
   | 闽南红砖墙体 | `(156–172, 76–88, 56–66)` | `42–52` | `0` | 配浅米灰砖缝 `(196,188,174)` |
   | 枣红木门窗/格栅/柱廊梁架 | `(124–144, 36–44, 32–38)` | `82–94` | `16–24` | `SnowRemove = 255` |
   | 南普陀古刹闽南彩脊瓦 / 朱红大柱 | 瓦以 `P7_U6U7_Photos` 实景翠绿/青灰+暖红琉璃与剪瓷雕为准 / 柱 `(148–166, 34–40, 30–34)` | `140–160` / `96` | `120` / `28` | 实景校对天王殿、大雄宝殿与八角大悲殿（忌套用北方纯黄瓦） |
   | 世茂双子塔银蓝灰玻璃幕墙 | 铝肋 `(206–218, 212–220, 218–226)` / 玻璃底 `(64–86, 98–118, 116–134)` | `180–220` | `80–120` | 配合 `_Gls.fbx` 外皮 + `_Win.fbx` 夜间亮窗 |
10. **法线与单面背面剔除渲染硬门禁**：
    - Blender 建模禁止依赖双面渲染掩盖反面；**每个资产交付前必须用 Cycles 开启 `ShaderNodeNewGeometry.Backfacing -> Transparent BSDF` 渲染至少 4 张多视角 QA 图**（正立面、45° 斜角、背面/细节特写、顶视对齐图），并逐张人工目视确认 **0 破洞、0 黑面、0 牌匾遮挡/截字、0 浮空**！
11. **⚠️ CS2 固定位扩展预制体模板与裁剪盒铁律（已反编译 `Game.dll` `BuildingInitializeSystem.OnUpdate` 证实！）**：
    - U1–U6 全部 6 个固定位附着扩展升级在 CS2 编辑器导入时**必须选择 `University01 Extension Wing`（综合性大学扩建楼，`BuildingExtensionPrefab`）**，**严禁选择 `University01 Park` 或 `University01 Library`**（后两者是自由拖拽 `BuildingPrefab`）。
    - **裁剪盒底层机制（`IL_06CF–09BE`）**：`BuildingInitializeSystem` 会强制覆写 `BuildingExtensionPrefab` 的 `ObjectGeometryData.m_Bounds.xz`——若 `m_OverrideLotSize > (0,0)` 则直接采用 `m_OverrideLotSize × 8m`；否则读取 `ServiceUpgrade.m_Buildings[0]` 的地块大小！刚从 `University01 Extension Wing` 克隆的扩展默认仍挂着原版小地块 `University01`，所以**必须将 `ServiceUpgrade.m_Buildings` 改指 `XMUCampusBase`（`104×92`）且/或将 `m_OverrideLotSize` 设为 `(104, 92)`**（并删除原版残留 `BuildingTerraformOverride`），方可将视锥与阴影裁剪盒扩展至全校 `832m × 736m`，彻底杜绝旋转/拉近消失与黑影！
    - `University01 Park` 仅用于自由拖拽放置的 `Sub-Building`（如 U7 `XMUShimaoTwinTowers`，并需将地块设为 `20×14`）。

---

## 4. 单包交付验收门禁（Done Definition）与终审合装流程

### 4.1 Astra 与 Antigravity 每完成 1 个升级包的自检清单
- [ ] `01_Reference_Design/P*_Spec.md`：记录实测尺寸、蓝图对齐坐标、LOD 顶点数/面数、QA 图说明及 **`en-US` / `zh-HANS` 双语本地化 JSON 片段**；
- [ ] `06_Scripts/generate_p*_textures.py` + `build_p*_*.py`：可一键从源码无头复现；
- [ ] `02_Blender_Models/P*_*/`：含主 `.blend` 及 `previews/` 下 ≥ 4 张开启背面剔除的 Cycles QA 图；
- [ ] `04_ProjectFiles/<AssetName>/`：含主 `.fbx`、`_LOD1.fbx`、`_LOD2.fbx`、所需的零材质 `_Win.fbx` / `_Gls.fbx` / `_Wtr.fbx`、5 张 2K PNG 及完整 `settings.json`（10 条 `sharedAssets`）；
- [ ] 通过 `py 06_Scripts/pack_cs2_textures.py --validate --name <AssetName> --dir 04_ProjectFiles/<AssetName>` → **`0 error(s)`**；
- [ ] 通过 Python 自动化核查：`emis_max == 0`、`mask_B_max == 0`、`low_horiz(<0.10m) == 0`（含水体/广场/体育场）、单 FBX 顶点 `< 50,000`、特殊子网格 `0` 材质。

### 4.2 最终统一审验与 `v1.0.0` 合装发布（由 Antigravity 执行）
1. **跨包全校 193 栋合装验证**：Antigravity 运行全校终极合成脚本，将已发 `XMUCampusBase`（167 栋 + 地面）与 U1–U6（26 处 + 3 校门）一次性导入 Blender 渲染全校鸟瞰与交界近景，验证 **0 穿模、0 越界、0 路堵门、色温完全统一**；
2. **统一合入公共文件**：将全部 7 个升级包的双语词条合入 `05_UI_Localization/Localization_{en-US,zh-HANS}.json`，更新 `README.md` 与 `HANDOFF.md`；
3. **CS2 `BuildingExtensionPrefab` & `Sub-Building` 自动化配置与验收**：提供 7 大升级包的编辑器一键挂接脚本/总装手册 → 用户在 CS2 沙盒中逐个点击升级验收满级 20,000 学生全校与 300m 世茂双子塔 → 归档 `v1.0.0` `.cok` 并正式提交 Git 标签 **`v1.0.0`**！

---

## 5. 已完成阶段成果存档索引（M1 – Phase 3）

| 阶段 | Git 提交 / 标签 | 交付成果摘要 |
| :---: | :---: | :--- |
| **M1** | `2bef3cf` / `v0.1.0-m1` | 群贤楼（`XMUQunxianHall`）+ 陈嘉庚铜像（`XMUTanKahKeeStatue`），归档 `07_Build_Releases/M1_v0.1.0/XMUQunxianHall.cok`（`19.78 MB`），后已同步清零 `emis_max = 0` |
| **Phase 0** | `591da76`, `9652188` | Astra V1.2 OSM 底图并入、方案 2 `104×92` 无碰撞工程蓝图 `CS2_Campus_Blueprint_v4.json/.svg`、`XMUCampusMassing` 全校白模实机验收 |
| **Phase 1** | `037151b` | 2K 零自发光嘉庚共享 Trim Sheet + 8 套 Tier 3 标准化母版 `XMUKit*` 实机抽检保存 |
| **Phase 2** | `c487372` | 9 栋 Tier 1 英雄建筑精雕（群贤四翼 + 科艺/人类博物馆/经院/化学/化学报告厅），全量 `emis_max = 0` + 原生 `_Win` 实机验收 |
| **Phase 3** | `6d5f586` / **`v0.2.0-base`** | 无闪烁 `XMUCampusBase`（`104×92`，移除 `Z=0` 假草坪，铺装 `≥12cm` + 落地裙边 + 化学湖 `_Wtr`）+ 4 组 Tier 2（22 栋）+ 4 组 Tier 3（135 栋）+ 自动总装脚本 [apply_p3_campus_base_prefab.py](./06_Scripts/apply_p3_campus_base_prefab.py)，`XMUCampusBase.cok`（`155.76 MB`）实机验收通过 |
| **Phase 4–7 & 终验** | **`v1.0.0`** | 7 大升级包（U1–U7，11 套新资产）+ 7 套定制升级矢量图标 + `UniqueObject` 全城限建 1 座 + 230 棵原生 CS2 棕榈树（225 棵全校 + 5 棵芙蓉湖半岛）+ PBR 水面替换 `_Wtr` + `BuildingExtensionPrefab` 裁剪修复 + 逸夫楼 Z-fighting & 世茂双子塔 LOD1/2 玻璃色温修复；统一构筑 **`XMU_Siming_Campus_v1.0.0.cok`**（`250.67 MB`，31 顶层 Prefab / 9 图标 / 44 `.loc`），实机终验通过！ |
