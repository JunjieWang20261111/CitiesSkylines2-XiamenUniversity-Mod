# Base Pack Milestone Release Notes — `v0.2.0-base`（厦门大学思明校区 · 全校初版基础包）

> **发布状态**：✅ 已完成 Cities: Skylines II `v1.7.0f1` 官方编辑器总装与正常游戏实机验收  
> **归档产物**：`07_Build_Releases/Base_v0.2.0/XMUCampusBase.cok`（注：`.cok` 二进制大文件由 `.gitignore` 排除，不入 Git 历史，请在发布 GitHub Release 时作为附件上传）

---

## 一、构建校验信息（Artifact Verification）

| 项目 | 数值 |
| :--- | :--- |
| **文件名** | `XMUCampusBase.cok` |
| **文件大小** | `155.76 MB`（`163,325,806 bytes`） |
| **SHA-256** | `0BD9AB67F1EC15D1F66FFF7EC91A0150278E444B61D942C644E689FAADC31115` |
| **地块规格** | **`104 × 92` 格（`832.0m × 736.0m` = `0.612 km²`）**，南侧大学路/环岛南路临街接驳（`AccessType = Front`） |
| **适用游戏版本** | Cities: Skylines II `v1.7.0f1`（纯资产 `.cok` 模组，零 C# 代码依赖） |

---

## 二、初版基础包内容清单（167 栋建筑 + 铜像 + 全校路网/广场/化学湖）

1. **主地块骨架 `XMUCampusBase`**：
   - 无 `Z = 0.000m` 假草坪面片（由 CS2 原生地表草皮无缝呈现零闪烁、自适应四季与冬季积雪）；
   - 实测 OSM 校园柏油主干道/支路、红陶砖步行道、碎石园路、鲁迅广场环岛、群贤仪式广场、西区/三家村广场、南侧 `832m × 7.4m` 滨海迎宾长廊与福建花岗岩/红砖围墙均抬升至 `Z = 0.120–0.245m` 并配 `Z = 0` 落地侧裙（全 LOD 实测 `low_horiz(<0.10m) = 0`，`0` 闪烁、`0` 路压楼）；
   - 含独立零材质化学湖静态水面 `XMUCampusBase_Wtr.fbx`（`Z = 0.300m`）；
   - 完整平整预留 **6 大固定位升级槽位**（U1 三校门、U2 颂恩五楼与芙蓉湖、U3 体育建筑群、U4 图书馆、U5 建南四楼、U6 南普陀寺古刹）。
2. **10 栋 Tier 1 英雄建筑 + 陈嘉庚铜像（全 2K 5 贴图 + `_Win` 夜间视差窗 + LOD1/2，`emis_max = 0`）**：
   - 群贤楼群 5 栋：`XMUQunxianHall`、`XMUNangyingHall`、`XMUTonganHall`、`XMUJimeiHall`、`XMUYingxueHall` + `XMUTanKahKeeStatue`；
   - 公共与学院地标 5 栋：`XMUScienceArtCenter`、`XMUAnthropologyMuseum`、`XMUSchoolOfEconomics`、`XMUChemistryBuilding`、`XMUChemistryLectureHall`。
3. **4 组 Tier 2 半定制片区群（22 栋，全原点 `(0,0,0)`，`emis_max = 0` + 原生 `_Win`）**：
   - `XMUTier2WestAcademic`（6 栋：卢嘉锡/亦玄/群贤二/同安二/集美二/基金）、`XMUTier2NanqiangCore`（5 栋：南强三排/自钦/逸夫）、`XMUTier2NorthGuoguang`（6 栋：国光1-3/克立/建文/科学）、`XMUTier2CanteensFurong`（5 栋：芙蓉三/勤业/芙蓉/南光/东苑餐厅）。
4. **4 组 Tier 3 校园片区群（135 栋，全原点 `(0,0,0)`，`emis_max = 0` + `6,768` 面原生 `_Win`）**：
   - `XMUTier3North`（48 栋）、`XMUTier3CoreEast`（27 栋）、`XMUTier3FurongShijing`（40 栋）、`XMUTier3NanguangBaicheng`（20 栋）。
5. **写实超大型大学游戏平衡数值**：
   - 综合性大学（Level 4）｜初始学生容量 **`10,000`**（满级 7 升级后 `20,000`）｜建造成本 **`₡3,500,000`**｜月维护 **`₡220,000`**｜教职工 **`850`**｜含 7 段隐形校内步行主干道与 8 处师生生成点。

---

## 三、本地安装与测试方法

1. 将 `XMUCampusBase.cok`（及 `.cok.cid`）复制至：  
   `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\.packages\`
2. 完整重启游戏，进入存档后在 **教育与研究 → 大学** 菜单中即可放置 `104 × 92` 格的 **“厦门大学（思明校区）”**。
