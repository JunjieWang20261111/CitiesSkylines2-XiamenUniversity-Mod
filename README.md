# 厦门大学（思明校区）全校复刻模组 | Xiamen University Siming Campus Pack (Cities: Skylines II)

> 一套 100% 原创的《城市：天际线 2》（Cities: Skylines II `v1.7.0f1+`）**厦门大学思明校区全校复刻纯资产模组**（零 C# 代码依赖 · MIT 开源），基于 OpenStreetMap WGS84 实测校准底图与方案 2 紧凑工程蓝图（`104×92` 格 = `832m × 736m`，南侧接驳大学路/环岛南路），以**嘉庚建筑风格**完整还原百年名校风貌。  
> **🎉 `v1.0.0` 正式版已通过实机全功能验收并打包为 `250.67 MB` 单一自包含 `.cok`（31 套顶层资产 · 193 处全校与南普陀古建 · 3 校门 · 300m 世茂双子塔 · 230 棵原生棕榈树 · 9 张定制矢量图标 · 中英双语 · `UniqueObject` 全城限建 1 座）** — 详见 [v1.0.0 正式发布说明](./07_Build_Releases/v1.0.0/RELEASE_NOTES.md)。

---

## 一、架构设计与全周期进度（`v1.0.0` 已完工 ✅）

采用 **骨架主建筑（`BuildingPrefab` + `UniqueObject` + `ObjectSubObjects` 3 级资产库）+ 6 个固定位自动长出扩展（`BuildingExtensionPrefab`，含南普陀寺）+ 1 个大半径自由摆放地标（`Sub-Building`）** 架构，写实超大型大学数值定位（初版 **10,000** → 满级 **20,000** 学生）：

- [x] **M1 先行验收模块（`v0.1.0-m1`）**：**群贤楼**（`XMUQunxianHall`，`78m×33m×21.8m`，现貌翠绿三川脊 + `_Win` 视差窗 + LOD1/2）+ 独立 Prop **陈嘉庚铜像及圆形花坛**（`XMUTanKahKeeStatue`）（详见 [M1 发布说明](./07_Build_Releases/M1_v0.1.0/RELEASE_NOTES.md)）
- [x] **Phase 0 基准与白模**：并入思明校区 OSM 实测校准底图（V1.2），生成无碰撞 CS2 `104×92` 工程蓝图（[CS2_Campus_Blueprint_v4.svg](./01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.svg)）与全校尺度白模验证
- [x] **Phase 1 共享嘉庚材质与 Tier 3 八大母版库**：`2048×2048` 嘉庚共享 PBR Trim Sheet 与 8 套带 `_Win` 视差窗 + LOD1/2 的标准化校园建筑母版（`XMUKit*`，覆盖 135 栋宿舍与通用楼，详见 [P1_Tier3_Kits_Spec.md](./01_Reference_Design/P1_Tier3_Kits_Spec.md)）
- [x] **Phase 2 初版基础包 9 栋 Tier 1 英雄建筑精雕**：群贤四翼（`XMUNangyingHall`、`XMUTonganHall`、`XMUJimeiHall`、`XMUYingxueHall`）及五大公共与学院地标（`XMUScienceArtCenter`、`XMUAnthropologyMuseum`、`XMUSchoolOfEconomics`、`XMUChemistryBuilding`、`XMUChemistryLectureHall`）
- [x] **Phase 3 初版基础包（`v0.2.0-base` · `XMUCampusBase`，`104×92` · 容量 `10,000`）**：无闪烁校园骨架（无 `Z=0` 假草坪、铺装 `≥12cm` 落地裙边）+ 4 组 Tier 2 半定制片区群（22 栋）+ 4 组 Tier 3 片区群（135 栋）+ 225 棵原生棕榈树 + `UniqueObject` 限建 1 座（详见 [Base_v0.2.0 发布说明](./07_Build_Releases/Base_v0.2.0/RELEASE_NOTES.md)）
- [x] **升级 1（`XMUGatesUpgrade` · 固定位）**：**校门建筑群**（大南校门、厦大西村校门、厦大白城校门）
- [x] **升级 2（`XMUSongenCluster` + `XMUSongenLake` · 固定位 · `+4,500`）**：**颂恩楼群与芙蓉湖**（嘉庚一~五号楼含 88.5m 21 层颂恩楼 + 173m 高光泽 PBR 波纹芙蓉湖、圆形亲水平台与 5 棵半岛原生棕榈树）
- [x] **升级 3（`XMUSportsComplex` + `XMUSportsHalls` · 固定位 · `+1,000`）**：**体育建筑群**（明培体育馆、王清明屋顶 50m 露天泳池游泳馆、天蓝跑道演武场与东主席台、上弦场半圆石阶看台与 8 篮球场）
- [x] **升级 4（`XMULibrary` · 固定位 · `+2,500`）**：**厦门大学图书馆**（红砖白石双塔、半圆拱玻璃中庭与绿化屋顶天井）
- [x] **升级 5（`XMUJiannanComplex` + `XMUJiannanWings` · 固定位 · `+2,000`）**：**建南大会堂楼群**（建南大会堂翠绿暖红重檐燕尾脊 + 成义/南安/南光三翼嘉庚弧形楼群）
- [x] **升级 6（`XMUNanputuoTemple` + `XMUNanputuoPagodas` · 固定位）**：**南普陀寺建筑群**（高光泽 PBR 放生池、双十一级万寿塔、天王殿「陀普南」匾、大雄宝殿、八角大悲殿、藏经阁与东西厢房共 11 处）
- [x] **升级 7（`XMUShimaoTwinTowers` · 校外自由摆放 · `20×14` / 1500m）**：**厦门世茂海峡大厦（世茂双子塔）**（300m 平行双风帆深钢蓝反射幕墙超高层 + 独立 5.58m 间距世茂 Emall 曲线裙楼，LOD0/1/2 色温无缝统一）
- [x] **终极发版（`v1.0.0` 满级 `.cok` 已实机终验并归档！🎉）**：详见 [v1.0.0 发布说明](./07_Build_Releases/v1.0.0/RELEASE_NOTES.md)

---

## 二、全校模型与建筑群渲染预览图廊（Blender Cycles 单面背面剔除实景渲染）

### 1. 全校 193 处满级鸟瞰、原生棕榈树布局与 7 套定制升级图标

| 全校 193 处满级鸟瞰（南侧大学路视角） | 北中轴：图书馆 · 大南校门 · 南普陀寺 | 南侧海滨：演武场 · 上弦场 · 建南 · 世茂 |
| :---: | :---: | :---: |
| ![Full Campus Aerial](./02_Blender_Models/P3_CampusBase/previews/v1_full_campus_01_aerial_south_all193.png) | ![North Axis](./02_Blender_Models/P3_CampusBase/previews/v1_full_campus_03_north_axis_library_nanputuo_danan.png) | ![South Axis](./02_Blender_Models/P3_CampusBase/previews/v1_full_campus_04_south_sports_jiannan_shimao.png) |

| 230 棵原生 CS2 棕榈树 3D BVH 防穿模布局 | 7 大可升级扩展包定制矢量 UI 图标 |
| :---: | :---: |
| ![Campus Palms Layout](./02_Blender_Models/P3_CampusBase/previews/v1_campus_palms_layout.png) | ![Upgrade Icons Contact Sheet](./05_UI_Localization/Icons/v1_upgrade_icons_contact_sheet.png) |

### 2. 初版基础包 — Tier 1 英雄地标（群贤楼群 & 五大学院/公共地标）

| 群贤楼正面与陈嘉庚铜像广场 | 群贤四翼（囊萤 · 同安 · 集美 · 映雪） | 陈嘉庚铜像及圆形花坛特写 |
| :---: | :---: | :---: |
| ![Qunxian Hall Front](./02_Blender_Models/M1_QunxianHall/previews/preview_01_front_plaza.png) | ![Qunxian Wings](./02_Blender_Models/P2A_QunxianWings/previews/p2a_01_ensemble_front.png) | ![Tan Kah Kee Statue](./02_Blender_Models/M1_QunxianHall/previews/preview_04_statue_closeup.png) |

| 科学艺术中心（弧形柱廊与阶梯山墙） | 人类博物馆（历史前廊与古炮） | 经济学院（柱廊主立面与连廊） |
| :---: | :---: | :---: |
| ![Science Art Center](./02_Blender_Models/P2B_ScienceArt_Museum/previews/qa_sciart_01_front_staircase_gable.png) | ![Anthropology Museum](./02_Blender_Models/P2B_ScienceArt_Museum/previews/qa_museum_01_front_portico_cannons.png) | ![School of Economics](./02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_01_front_portico_hero.png) |

| 化学楼（嘉庚绿瓦红砖主楼） | 化学报告厅（双坡礼堂山墙） | Tier 3 嘉庚八大标准化母版库 |
| :---: | :---: | :---: |
| ![Chemistry Building](./02_Blender_Models/P2B_Chemistry/previews/qa_01_chem_bldg_front_hero.png) | ![Chemistry Lecture Hall](./02_Blender_Models/P2B_Chemistry/previews/qa_04_lecture_hall_front_hero.png) | ![Tier 3 Kits](./02_Blender_Models/Base_Kits/previews/p1_01_all_8_kits_front.png) |

### 3. 初版基础包 — Tier 2 核心教学与生活片区

| 南强三排绿瓦教学楼群 | 自钦楼与逸夫楼（国际学术交流中心） | 勤业餐厅与芙蓉三楼 |
| :---: | :---: | :---: |
| ![Nanqiang Greenroofs](./02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_02_nanqiang_greenroofs_hero.png) | ![Ziqin and Yifu](./02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_03_ziqin_yifu_hero.png) | ![Qinye and Furong 3](./02_Blender_Models/P3_Tier2_CanteensFurong/previews/p3t2c_02_qinye_furong3_hero.png) |

### 4. 7 大可升级扩展包精选渲染（U1 – U7）

| U1 大南校门 | U1 厦大西村校门 | U1 厦大白城校门 |
| :---: | :---: | :---: |
| ![Danan Gate](./02_Blender_Models/P4_U1_Gates/previews/gate_danan_front.png) | ![Xicun Gate](./02_Blender_Models/P4_U1_Gates/previews/gate_xicun_front.png) | ![Baicheng Gate](./02_Blender_Models/P4_U1_Gates/previews/gate_baicheng_front.png) |

| U2 颂恩楼群与芙蓉湖全景 | U2 21 层颂恩楼顶冠与牌匾特写 | U4 厦门大学图书馆（东南斜视） |
| :---: | :---: | :---: |
| ![Songen and Furong Lake](./02_Blender_Models/P5_U2_Songen/previews/p5_u2_01_east_across_furong_lake.png) | ![Songen Crown Closeup](./02_Blender_Models/P5_U2_Songen/previews/p5_u2_02_songen_crown_plaque_closeup.png) | ![XMU Library](./02_Blender_Models/P4_U4_Library/previews/02_Southeast.png) |

| U3 演武场（天蓝跑道与东主席台） | U3 上弦场（半圆阶梯看台与篮球场） | U3 明培体育馆与王清明屋顶泳池 |
| :---: | :---: | :---: |
| ![Yanwu Field](./02_Blender_Models/P6_U3_Sports/previews/p6_u3_01_yanwu_field_aerial.png) | ![Shangxian Field](./02_Blender_Models/P6_U3_Sports/previews/p6_u3_02_shangxian_amphitheater.png) | ![Mingpei and Pool](./02_Blender_Models/P6_U3_Sports/previews/p6_u3_03_mingpei_and_pool_aerial.png) |

| U5 建南大会堂与成义/南安/南光弧形楼群 | U5 建南大会堂正立面重檐燕尾脊 | U6 南普陀寺建筑群（中轴鸟瞰） |
| :---: | :---: | :---: |
| ![Jiannan Crescent](./02_Blender_Models/P6_U5_Jiannan/previews/p6_u5_01_jiannan_4hall_crescent_aerial.png) | ![Jiannan Auditorium Front](./02_Blender_Models/P6_U5_Jiannan/previews/p6_u5_02_jiannan_auditorium_front_closeup.png) | ![Nanputuo Temple Axial](./02_Blender_Models/P7_U6_Nanputuo/previews/02_Axial.png) |

| U6 南普陀放生池 · 双万寿塔 · 天王殿 | U7 300m 世茂双子塔（平行双风帆深钢蓝幕墙） | U7 世茂 Emall 商业裙楼与 5.58m 独立广场 |
| :---: | :---: | :---: |
| ![Nanputuo South](./02_Blender_Models/P7_U6_Nanputuo/previews/01_South.png) | ![Shimao Twin Towers](./02_Blender_Models/P7_U7_Shimao/previews/02_oblique.png) | ![Shimao Emall](./02_Blender_Models/P7_U7_Shimao/previews/06_emall.png) |

---

## 三、开源可复用技能包：`CitiesSkylines2自定义资产模组开发技能`

为了方便其他开发者或 AI 智能体复现这套工作流、开发全新的《城市：天际线 2》地标/大学/枢纽/建筑群纯资产模组，我们将本项目沉淀的全部通用方法论、14 条 CS2 `v1.7.0f1+` 实机排雷铁律、多智能体零冲突契约与 **5 套零硬编码自动化校验/解码脚本** 整理为了标准 Agent Skill，直接内置于仓库 [`.agents/skills/CitiesSkylines2自定义资产模组开发技能/`](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/)：

- **技能入口**：[SKILL.md](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/SKILL.md)
- **中文实战经验手册**：[CitiesSkylines2自定义资产模组开发实战经验手册.md](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/CitiesSkylines2自定义资产模组开发实战经验手册.md)
- **深度参考**：[14 条引擎铁律](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/references/cs2_engine_pitfalls_and_laws.md) · [架构与多智能体契约](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/references/architecture_and_multi_agent_contract.md) · [Odin Prefab / `.loc` / 图标 / 原生树 GUID](./.agents/skills/CitiesSkylines2自定义资产模组开发技能/references/prefab_odin_loc_icons_foliage.md)
- **内置 5 套便携脚本（`scripts/`）**：`validate_cs2_asset.py`（5 贴图严格校验）、`audit_fbx_geometry.py`（Blender 顶点/材质槽/反地形 Z-fighting/2D SAT 共面检测）、`write_cs2_loc.py`（二进制 `.loc` 读写）、`audit_cok_package.py`（`.cok` 解压审计）、`extract_native_guids.py`（零依赖 Unity v22 `resources.assets` 原版 `UnityGUID` 提取器）。

> 克隆本仓库后，支持 `.agents/skills/` 规范的 AI 编程智能体（如 Antigravity）将自动发现并加载该技能；也可以直接将其拷贝到你本地的全局技能目录中用于新项目。

---

## 四、从源码复现蓝图与资产

```powershell
# 0. 基于思明校区 OSM 校准底图重新生成 CS2 v4.0 工程蓝图（JSON + SVG）
py 06_Scripts/generate_campus_blueprint.py

# 1. 生成 M1 群贤楼 2K CS2 PBR 5 贴图、精模 + _Win 视差窗、陈嘉庚铜像与 LOD1/LOD2
py 06_Scripts/generate_m1_qunxian_textures.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_qunxian_detailed.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_tankahkee_statue.py
& "E:\Blender\blender.exe" --background --python 06_Scripts/build_m1_lods.py

# 2. 复现 Phase 1（8 套 Tier 3 母版）、Phase 2（9 栋英雄建筑）、Phase 3（基础包）与 Phase 4–7（7 大升级包）
#    所有脚本均位于 06_Scripts/，统一遵循 generate_*_textures.py -> build_*.py -> pack_cs2_textures.py --validate

# 3. 自动化装配 v1.0.0 全校 Prefab、7 套矢量图标、230 棵原生棕榈树与双语 .loc（导入网格后关闭 CS2 执行）
py 06_Scripts/generate_v1_upgrade_icons.py
& "E:\Blender\blender.exe" -b --factory-startup --python 06_Scripts/generate_v1_campus_palms.py
py 06_Scripts/apply_p3_campus_base_prefab.py
py 06_Scripts/apply_v1_all_upgrades_prefabs.py
```

详细规划见 [XMU_Mod_Master_Plan.md](./XMU_Mod_Master_Plan.md)，多智能体协作规范与技术契约见 [HANDOFF.md](./HANDOFF.md)。

---

## 五、仓库目录结构

```text
XMU/
├── .agents/skills/CitiesSkylines2自定义资产模组开发技能/  # 通用可复用 CS2 纯资产模组开发 Agent Skill
├── XMU_Mod_Master_Plan.md                               # 全校复刻任务总规划 (v4.1)
├── HANDOFF.md                                           # 多智能体协作交接与 CS2 技术契约手册 (v4.4)
├── 01_Reference_Design/                                 # OSM 测绘基准、CS2 蓝图 JSON/SVG、规格书与组装指南
├── 02_Blender_Models/                                   # Blender 5.3 原创 3D 工程（白模/精模/母版库/LOD/QA预览图）
├── 03_Texture_Sources/                                  # 原创 PBR 图集配置与高度场源
├── 04_ProjectFiles/                                     # 符合 CS2 官方 Asset Importer 规范的纯英文无下划线导入目录
├── 05_UI_Localization/                                  # Inkscape SVG/PNG 菜单与升级图标 + en-US / zh-HANS 本地化
├── 06_Scripts/                                          # 蓝图、程序化建模/贴图、绿化、图标与 Prefab 自动装配脚本
└── 07_Build_Releases/                                   # 正式打包 .cok (.gitignore) 与各里程碑 SHA-256 发布说明
```

## 开发工具链与开源许可
- **Cities: Skylines II** (`v1.7.0f1`) + **Skyve** · **Blender 5.3.1** · **Inkscape 1.4.4** · **Python 3.14**（NumPy / Pillow）
- 全仓库采用宽松的 **MIT License** 开源（详见 [LICENSE](./LICENSE)）。
