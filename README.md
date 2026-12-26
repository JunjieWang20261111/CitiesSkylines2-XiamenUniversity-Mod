# 厦门大学（思明校区）全校复刻模组 | Xiamen University Siming Campus Pack (Cities: Skylines II)

> 一套 100% 原创的《城市：天际线 2》（Cities: Skylines II）**厦门大学思明校区全校复刻教育建筑模组**（MIT 开源），基于 OpenStreetMap WGS84 实测校准底图与方案 2 紧凑工程蓝图（`104×92` 格 = `832m × 736m`，南侧接驳大学路/环岛南路），以**嘉庚建筑风格**还原百年名校风貌。

## 架构设计与开发进度（v4.1 Roadmap）

采用 **骨架主建筑（`BuildingPrefab` + `ObjectSubObjects` 3 级资产库）+ 6 个固定位自动扩展（`BuildingExtensionPrefab`，含南普陀寺）+ 1 个大半径自由摆放地标（`Sub-Building`）** 架构，写实超大型大学数值定位（初版 **10,000** → 满级 **20,000** 学生）：

- [x] **M1 先行验收模块（`v0.1.0-m1` 已实机通过，将 100% 复用至初版基础包）**：**群贤楼**（`XMUQunxianHall`，`78m×33m×21.8m`，现貌翠绿三川脊 + `_Win` 视差窗 + LOD1/2）+ 独立 Prop **陈嘉庚铜像及圆形花坛**（`XMUTanKahKeeStatue`）（详见 [M1 发布说明](./07_Build_Releases/M1_v0.1.0/RELEASE_NOTES.md)）
- [x] **Phase 0 基准与白模（v4.1 已实机验收满意）**：并入思明校区 OSM 实测校准底图（V1.2），生成无碰撞 CS2 `104×92` 工程蓝图（[CS2_Campus_Blueprint_v4.svg](./01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.svg)）与 `XMUCampusMassing` 全校 3D 色块白模（含南普陀寺、已校准大南校门朝向与演武场东侧主席台）
- [x] **Phase 1 共享嘉庚材质与 Tier 3 八大母版库（已实机抽检保存）**：生成 `2048×2048` 嘉庚共享 PBR Trim Sheet 与 8 套带 `_Win` 视差窗 + LOD1/2 的标准化校园建筑母版（`XMUKit*`，覆盖 135 栋宿舍与通用楼，详见 [P1_Tier3_Kits_Spec.md](./01_Reference_Design/P1_Tier3_Kits_Spec.md)）
- [x] **Phase 2 初版基础包 9 栋 Tier 1 英雄建筑精雕（9/9 校验 `0 error(s)` + Cycles 背面剔除视觉 QA 通过）**：含群贤四翼（`XMUNangyingHall`、`XMUTonganHall`、`XMUJimeiHall`、`XMUYingxueHall`）及五大公共与学院地标（`XMUScienceArtCenter`、`XMUAnthropologyMuseum`、`XMUSchoolOfEconomics`、`XMUChemistryBuilding`、`XMUChemistryLectureHall`），均配 2K 5 贴图、`_Win`/`_Gls`、LOD1/2 与中英双语本地化
- [x] **Phase 3 初版基础包已实机验收发布（`v0.2.0-base` · `XMUCampusBase`，`104×92` 格 · 容量 10,000）**：完成 `XMUCampusBase` 无闪烁校园骨架（移除 `Z=0` 假草坪、铺装抬升 `≥12cm` 配落地裙边 + 化学湖 `_Wtr`）、4 组 Tier 2 半定制片区群（22 栋）与 4 组 Tier 3 片区群（135 栋），全库 28 资产 `emis_max = 0`，经自动化总装脚本（[apply_p3_campus_base_prefab.py](./06_Scripts/apply_p3_campus_base_prefab.py)）合装导出 `155.76 MB` `XMUCampusBase.cok` 并通过 CS2 沙盒实机验收（详见 [Base_v0.2.0 发布说明](./07_Build_Releases/Base_v0.2.0/RELEASE_NOTES.md)）
- [x] **升级 1（`XMUGatesUpgrade` · 固定位）**：**校门建筑**（大南校门、厦大西村校门、厦大白城校门 — Astra 完成，总协调终审通过）
- [x] **升级 2（`XMUSongenCluster` + `XMUSongenLake` · 固定位 · +4,500）**：**颂恩楼群与芙蓉湖**（嘉庚一~五号楼含 88.5m 21 层颂恩楼 + 173m 高光泽 PBR 波纹芙蓉湖、圆形亲水平台与 5 棵芙蓉湖半岛原生棕榈树 — Antigravity 完成）
- [x] **升级 3（`XMUSportsComplex` + `XMUSportsHalls` · 固定位 · +1,000）**：**体育建筑群**（明培体育馆、王清明屋顶 50m 露天泳池高光泽 PBR 游泳馆、天蓝跑道演武场与东主席台、上弦场半圆石阶看台与 8 篮球场 — Antigravity 完成）
- [x] **升级 4（`XMULibrary` · 固定位 · +2,500）**：**厦门大学图书馆**（红砖白石双塔、半圆拱玻璃中庭与绿化屋顶天井 — Astra 完成，总协调终审通过）
- [x] **升级 5（`XMUJiannanComplex` + `XMUJiannanWings` · 固定位 · +2,000）**：**建南大会堂楼群**（建南大会堂翠绿暖红重檐燕尾脊 + 成义/南安/南光三翼嘉庚弧形楼群 — Antigravity 完成）
- [x] **升级 6（`XMUNanputuoTemple` + `XMUNanputuoPagodas` · 固定位）**：**南普陀寺建筑群**（高光泽 PBR 放生池、双十一级万寿塔、天王殿「陀普南」匾、大雄宝殿、八角大悲殿、藏经阁与东西厢房 — Astra 完成，总协调终审通过）
- [x] **升级 7（`XMUShimaoTwinTowers` · 自由指定放置位置 · `20×14` / 1500m）**：**厦门世茂海峡大厦（世茂双子塔）**（300m 平行双风帆深钢蓝反射幕墙超高层 + 独立 5.58m 间距世茂 Emall 曲线裙楼，LOD0/1/2 色温无缝统一 — Astra 完成，总协调精修终审通过）
- [x] **终极发版（`v1.0.0` 满级 `.cok` 已实机终验并归档！🎉）**：31 套顶层资产（193 处校园与南普陀古建 + 3 校门 + 300m 世茂双子塔 + 230 棵原生 CS2 棕榈树）、9 张定制矢量 UI 图标、44 份中英双语 `.loc`、`UniqueObject` 限建 1 座机制全部合一打包为 `250.67 MB` 自包含 `XMU_Siming_Campus_v1.0.0.cok`（SHA-256 `E4894C2F...0A3408`）并完成 CS2 正常游戏实机验收（详见 [v1.0.0 正式发布说明](./07_Build_Releases/v1.0.0/RELEASE_NOTES.md)）

## 已验收 M1 渲染预览

| 群贤楼正面与陈嘉庚铜像广场 | 群贤楼高空两翼单面剔除核验 | 陈嘉庚铜像及花坛特写 |
| :---: | :---: | :---: |
| ![Qunxian Hall Front](./02_Blender_Models/M1_QunxianHall/previews/preview_01_front_plaza.png) | ![Qunxian Hall Wing Aerial](./02_Blender_Models/M1_QunxianHall/previews/preview_06_wing_aerial.png) | ![Tan Kah Kee Statue](./02_Blender_Models/M1_QunxianHall/previews/preview_04_statue_closeup.png) |

## 从源码复现蓝图与 M1 资产

```powershell
# 0. 基于思明校区 OSM 校准底图重新生成 CS2 v4.0 工程蓝图（JSON + SVG）
py 06_Scripts/generate_campus_blueprint.py

# 1. 生成 M1 群贤楼 2K CS2 PBR 5 贴图、精模 + _Win 视差窗、陈嘉庚铜像与 LOD1/LOD2
py 06_Scripts/generate_m1_qunxian_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_qunxian_detailed.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_tankahkee_statue.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_lods.py

# 2. 校验 CS2 官方资产目录规范（M1）
py 06_Scripts/pack_cs2_textures.py --validate --name XMUQunxianHall --dir 04_ProjectFiles/XMUQunxianHall
py 06_Scripts/pack_cs2_textures.py --validate --name XMUTanKahKeeStatue --dir 04_ProjectFiles/XMUTanKahKeeStatue

# 3. 复现 Phase 1（8 套 Tier 3 母版）与 Phase 2（9 栋 Tier 1 英雄建筑）
py 06_Scripts/generate_p1_jiageng_trimsheet.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p1_tier3_kits.py
py 06_Scripts/generate_p2a_qunxian_wings_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p2a_qunxian_wings.py
py 06_Scripts/generate_p2b_sciart_museum_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p2b_sciart_museum.py
py 06_Scripts/generate_p2b_economics_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p2b_economics.py
py 06_Scripts/generate_p2b_chemistry_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_p2b_chemistry.py
```

详细规划见 [XMU_Mod_Master_Plan.md](./XMU_Mod_Master_Plan.md)，多智能体协作规范与技术契约见 [HANDOFF.md](./HANDOFF.md)。

## 目录结构

```text
XMU/
├── XMU_Mod_Master_Plan.md       # 全校复刻任务总规划 (v4.0)
├── HANDOFF.md                   # 多智能体协作交接与 CS2 技术契约手册
├── 01_Reference_Design/
│   ├── Campus_Master_Map/       # 思明校区 OSM 测绘基准 + CS2 v4.0 蓝图 JSON/SVG
│   └── M1_QunxianHall_* / ...   # 各建筑测绘规格书、编辑器组装指南与实景参考图
├── 02_Blender_Models/           # Blender 5.3 原创 3D 工程（白模/精模/母版库/LOD）
├── 03_Texture_Sources/          # ArmorPaint / Photoshop 原创 PBR 源图与共享嘉庚材质库
├── 04_ProjectFiles/             # 符合 CS2 官方 Asset Importer 规范的纯英文无下划线导入目录
├── 05_UI_Localization/          # Inkscape SVG/PNG 菜单图标与 en-US / zh-HANS 本地化
├── 06_Scripts/                  # 蓝图生成、Blender 程序化建模/QA 与贴图校验脚本
└── 07_Build_Releases/           # 正式打包的 .cok 文件与实机验收发布记录
```

## 开发工具链与开源许可
- **Cities: Skylines II** (`v1.7.0f1`) + **Skyve** · **Blender 5.3.1** · **ArmorPaint** · **Photoshop 2026** · **Inkscape 1.4.4** · **PureRef** · **Python 3.14**
- 全仓库采用宽松的 **MIT License** 开源（详见 [LICENSE](./LICENSE)）。
