# Full Campus Release Notes — `v1.0.0`（厦门大学思明校区 · 全校满级复刻正式版）

> **发布状态**：✅ 已完成 Cities: Skylines II `v1.7.0f1` 官方资产编辑器统一打包与沙盒正常游戏全功能终验  
> **归档产物**：`07_Build_Releases/v1.0.0/XMU_Siming_Campus_v1.0.0.cok`（注：`.cok` 二进制大文件由 `.gitignore` 排除，不入 Git 历史，请在 GitHub Release / Paradox Mods 发布时作为附件上传）

---

## 一、构建校验信息（Artifact Verification）

| 项目 | 数值 |
| :--- | :--- |
| **文件名** | `XMU_Siming_Campus_v1.0.0.cok`（原编辑器导出名 `XMUCampusBase_d7f91ba1232eb2fc49abc4b21c7c0655.cok`） |
| **文件大小** | **`250.67 MB`**（`262,844,265 bytes`） |
| **SHA-256** | `E4894C2F6BAB89E36679C48C4691D9236E14918707CDC10B5F691142770A3408` |
| **包内条目总数** | **`1,108`**（含 **31 套顶层 Prefab** + 93 套 LOD0/1/2 Mesh Prefab + 127 Surface + 93 Geometry + 155 VTTexture + 44 `.loc` + **9 张 PNG UI 图标**） |
| **主地块规格** | **`104 × 92` 格（`832.0m × 736.0m` = `0.612 km²`）**，南侧大学路/环岛南路临街接驳（`AccessType = Front`） |
| **建筑唯一性机制** | **`UniqueObject = true`**（全城限建 1 座）+ 全部 7 个升级均锁定 **`m_ForbidMultiple = true`** |
| **满级大学容量** | 基础包 **`10,000`** + 7 升级 **`+10,000`** = 满级 **`20,000`** 名学生（写实超大型大学） |
| **适用游戏版本** | Cities: Skylines II `v1.7.0f1`（100% 原创纯资产 `.cok` 模组，零 C# 代码依赖，MIT 开源） |

---

## 二、完整收录内容清单（31 套资产 · 193 处全校地物 + 3 校门 + 南普陀寺 + 300m 世茂双子塔 + 230 棵原生棕榈树）

### 1. 初版校园基础包（`XMUCampusBase` · `104×92` · 初始容量 `10,000`）
- **校园骨架地面与路网**：无 `Z = 0.000m` 假草坪面片（由 CS2 原生地表草皮无缝呈现并自适应四季积雪）；全校柏油车行道、红陶砖步行道、广场平台均抬升 `Z ≥ 0.120m` 配落地裙边（`low_horiz = 0`）；内含 7 段隐形校内步行网、8 处师生生成点及化学湖水景。
- **10 栋 Tier 1 英雄精模 + 陈嘉庚铜像**：群贤楼（`XMUQunxianHall`）、陈嘉庚铜像（`XMUTanKahKeeStatue`）、囊萤楼、同安楼、集美楼、映雪楼、科学艺术中心、人类博物馆、经济学院、化学楼、化学报告厅。
- **4 组 Tier 2 半定制片区群（22 栋）**：西区理学院群（`XMUTier2WestAcademic`）、南强/自钦/逸夫核心群（`XMUTier2NanqiangCore`，已修复逸夫楼东端墙共面 Z-fighting）、北区国光/克立/建文群（`XMUTier2NorthGuoguang`）、五大食堂与芙蓉三群（`XMUTier2CanteensFurong`）。
- **4 组 Tier 3 校园片区群（135 栋）**：`XMUTier3North`（48 栋）、`XMUTier3CoreEast`（27 栋）、`XMUTier3FurongShijing`（40 栋）、`XMUTier3NanguangBaicheng`（20 栋）。
- **校园原生热带绿化（225 棵原生棕榈树）**：直接挂载 CS2 本体 4 种原生棕榈树（97 棵大王椰子 `RoyalPalmTree01`、78 棵椰子树 `CoconutPalmTree01`、29 棵银海枣 `SylvesterPalmTree01`、21 棵 `FloridaPalmTree01`），基于全校 19 个实体 FBX 的 3D BVH 防碰撞排布（距建筑 ≥ 3.2m、树距 ≥ 7.5m，锁定成年树龄 `PreserveAge = true`）。

### 2. 7 大可升级扩展包（6 固定位自动长出 + 1 校外自由摆放）

| 升级编号 | 资产名（含伴生体） | 类型 | 专属 UI 图标 | 容量增益 | 建造 / 月维护 | 核心亮点 |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **U1** | `XMUGatesUpgrade` | 固定位扩展 | ✅ | `+0` | ₡180K / ₡6K | 大南校门、厦大西村校门（统一花岗岩质感）、厦大白城校门三向落成 |
| **U2** | `XMUSongenCluster` + `XMUSongenLake` | 固定位扩展 | ✅ | **`+4,500`** | ₡1,600K / ₡85K | 嘉庚一~五号楼（含 88.5m 21 层颂恩楼）+ 173m 高光泽波纹 PBR 芙蓉湖 + 5 棵芙蓉湖半岛原生棕榈树 |
| **U3** | `XMUSportsComplex` + `XMUSportsHalls` | 固定位扩展 | ✅ | **`+1,000`** | ₡950K / ₡38K | 天蓝跑道演武场（含东侧主席台）+ 上弦场半圆石阶看台与 8 篮球场 + 明培体育馆 + 王清明屋顶 50m 露天泳池游泳馆 |
| **U4** | `XMULibrary` | 固定位扩展 | ✅ | **`+2,500`** | ₡1,100K / ₡42K | 厦门大学思明总馆（红砖白石双塔、拱券玻璃中庭与绿化屋顶天井） |
| **U5** | `XMUJiannanComplex` + `XMUJiannanWings` | 固定位扩展 | ✅ | **`+2,000`** | ₡1,250K / ₡49K | 建南大会堂翠绿重檐燕尾脊 + 成义/南安/南光三翼嘉庚国宝弧形楼群 |
| **U6** | `XMUNanputuoTemple` + `XMUNanputuoPagodas` | 固定位扩展 | ✅ | `+0` | ₡1,400K / ₡25K | 大南校门外千年古刹 11 处古建（放生池、双十一级万寿塔、天王殿「陀普南」匾、大雄宝殿、八角大悲殿、藏经阁及东西厢房） |
| **U7** | `XMUShimaoTwinTowers` | 校外自由摆 (`20×14`) | ✅ | `+0` | ₡2,800K / ₡65K | 300m 厦门世茂海峡大厦（平行双风帆深钢蓝反射幕墙、塔楼与 Emall 5.58m 独立安全间距、1500m 自由选址半径、LOD0/1/2 色温无缝统一） |

---

## 三、`v1.0.0` 实机精修与质量门禁清单

- **全库零白日过曝**：31/31 顶层资产 `_Emissive.png` 严格 `emis_max == 0`，所有夜间暖窗全部交由 CS2 原生 `_Win.fbx` 昼灭夜亮着色器驱动；
- **全库零假水面异常**：弃用 `v1.7.0f1` 引擎未支持的 `_Wtr.fbx`，芙蓉湖、南普陀放生池与王清明屋顶泳池统一采用主网格高光泽 PBR 波纹水面；
- **全库零旋转裁剪/消失**：U1–U6 统一采用 `BuildingExtensionPrefab`（`University01 Extension Wing`）并覆写 `m_OverrideLotSize = (104, 92)`，视锥与阴影裁剪盒与全校 `832m × 736m` 完全一致；
- **终验 2 项精细修复**：消除逸夫楼东端墙 LOD0/1/2 共面 Z-fighting 闪烁；校准世茂双子塔主材质幕墙及 `CONRAD / SHIMAO 世茂` 牌匾 PBR，彻底解决拉远切至 LOD1/LOD2 时突兀发蓝问题；
- **全套中英双语本地化与专属图标**：内置 9 张定制矢量 PNG 图标与 44 份 `en-US` / `zh-HANS` 本地化文件；历史白模 `XMUCampusMassing` 已彻底剔除。

---

## 四、本地安装方法

1. 将 `XMU_Siming_Campus_v1.0.0.cok` 与 `XMU_Siming_Campus_v1.0.0.cok.cid` 复制至：  
   `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\.packages\`
   *(若此前安装过 `v0.2.0-base` 的旧版 `XMUCampusBase.cok`，请先移除旧包避免 CID 冲突)*
2. 启动《城市：天际线 2》，进入存档后在 **教育与研究 → 大学** 菜单中放置唯一地标 **“厦门大学（思明校区）”**（`104 × 92` 格），点击建筑即可逐一解锁并观赏全部 7 大专属升级！
