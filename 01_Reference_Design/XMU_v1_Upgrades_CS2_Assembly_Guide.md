# 厦门大学（思明校区）`v1.0.0` 满级全套 7 大升级包 — CS2 资产编辑器总装与打包指南

> **适用版本**：Cities: Skylines II `v1.7.0f1` 官方资产编辑器  
> **资产源目录**：`E:\work\Cities Skylines 2\Mod Development\School\XMU\04_ProjectFiles\`  
> **全校 193 处地物 + 3 校门 + 世茂双子塔合装预检图**：`02_Blender_Models/P3_CampusBase/previews/v1_full_campus_01..04.png`（全量实测 **0 越界、0 穿模、39/39 正式资产 `emis_max = 0`**）

---

## 一、11 套新增升级资产导入清单（只需在编辑器中导入并「保存」，复杂属性可一键自动写入！）

> **导入前准备**：启动 CS2 官方资产编辑器（无需重导 Phase 1–3 已保存的 `XMUCampusBase` 及 19 个基础包资产）。

### 1. 先导入 4 个原点 `(0, 0, 0)` 静态配套子资产（均选 **`Static Object`** 模板并保存）
| 序号 | 资产目录（`04_ProjectFiles/`） | 归属升级包 | 包含内容 |
| :---: | :--- | :---: | :--- |
| 1 | **`XMUSongenLake`** | 挂入 U2 `XMUSongenCluster` | 173m 芙蓉湖驳岸、圆形亲水平台、半岛、黑天鹅与 `_Wtr` 水面 |
| 2 | **`XMUSportsHalls`** | 挂入 U3 `XMUSportsComplex` | 明培体育馆 + 王清明游泳馆（含屋顶 50m 露天蓝池 `_Wtr` & 白膜顶） |
| 3 | **`XMUJiannanWings`** | 挂入 U5 `XMUJiannanComplex` | 成义楼 + 南安楼 + 南光楼（三翼嘉庚配楼） |
| 4 | **`XMUNanputuoPagodas`** | 挂入 U6 `XMUNanputuoTemple` | 东西双十一级万寿塔 + 放生池 `_Wtr` + 山门亭 + 东西厢房与回廊 |

### 2. 再导入 6 个固定位附着扩展升级（`BuildingExtensionPrefab`，均选 **`Existing Prefab in Project`** → 继承原版大学附着扩展模板如 **`University01Extension`** / **`University01Library`** / **`University01Park`** 中带 `BuildingExtensionPrefab` 类型的扩展预制；或选择任意原版 `BuildingExtensionPrefab` 模板！）

> **如何辨别哪个原版模板是「固定位自动长出（`BuildingExtensionPrefab`）」？**  
> 在 CS2 编辑器模板搜索框搜 `University01` 或 `Extension`，选一个组件里写着 **`BuildingExtensionPrefab`** 且带有 **`ServiceUpgrade`**（如 **`University01ParkExtension`** / **`University01LibraryExtension`** / 任意高校自带的附着扩建扩展）导入即可！

| 升级编号 | 资产目录（`04_ProjectFiles/`） | 挂载原点 | 学生容量增量 | 建造成本 | 月维护费 | 附挂静态子件 `(0,0,0)` | 附加效果推荐 |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **U1 校门群** | **`XMUGatesUpgrade`** | `(0, 0, 0)` | `+0` | `₡180,000` | `₡6,000` | *(无)* | 校园吸引力 / 幸福度 |
| **U2 颂恩+芙蓉湖** | **`XMUSongenCluster`** | `(0, 0, 0)` | **`+4,500`** | `₡1,600,000` | `₡85,000` | **`XMUSongenLake`** | 大学教学扩容 + 休闲吸引力 |
| **U3 体育建筑群** | **`XMUSportsComplex`** | `(0, 0, 0)` | **`+1,000`** | `₡950,000` | `₡38,000` | **`XMUSportsHalls`** | 体育休闲 / 市民健康 |
| **U4 图书馆** | **`XMULibrary`** | `(0, 0, 0)` | **`+2,500`** | `₡1,100,000` | `₡42,000` | *(无)* | 毕业率加成（`GraduationModifier`） |
| **U5 建南大会堂** | **`XMUJiannanComplex`** | `(0, 0, 0)` | **`+2,000`** | `₡1,250,000` | `₡49,000` | **`XMUJiannanWings`** | 学术礼堂 + 毕业率/文旅吸引力 |
| **U6 南普陀寺** | **`XMUNanputuoTemple`** | `(0, 0, 0)` | `+0` | `₡1,400,000` | `₡25,000` | **`XMUNanputuoPagodas`** | 千年古刹顶级旅游吸引力与幸福度 |

### 3. 最后导入 1 个自由指定摆放位置的 `Sub-Building` 升级（U7 世茂双子塔）
| 升级编号 | 资产目录（`04_ProjectFiles/`） | 预制模板选择 | 地块尺寸 | 学生容量 | 建造成本 | 月维护费 | 关键清理项 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **U7 世茂双子塔** | **`XMUShimaoTwinTowers`** | `Existing Prefab in Project` → 原版可自由摆放的大学子建筑模板（带 `BuildingPrefab` + `ServiceUpgrade`，如 **`University01Park`** 或 **`University01Library`**） | **`20 × 14` 格**<br>(`160m × 112m`) | `+0` | `₡2,800,000` | `₡65,000` | 删掉旧 `BuildingTerraformOverride` 与旧子物体；将 `ServiceUpgrade.Buildings` 指向 **`XMUCampusBase`**，并设置大半径可放置距离（如 `Max Placement Distance = 1500`）！ |

---

## 二、挂接配置与「零空指针」自动装配方案

就像 Phase 3 的 `apply_p3_campus_base_prefab.py` 一样：
1. **你只需先在 CS2 资产编辑器中把上面 11 个文件夹按类型导入并点击一次保存**（确保它们都在 `ImportedData\2003df41c774329a\` 下生成了 `.Prefab` 与 `.cid`）；
2. **随后直接告诉我「11 个升级资产已导入」**，我即可读取这 11 个真实生成出来的 `.Prefab` 结构与 `CID`，一键运行自动配置脚本（先自动备份到 `07_Build_Releases/v1.0.0/prefab_backups/`）：
   - 将全部 **7 个升级包** 的 `ServiceUpgrade.m_Buildings` 精准绑定到你的 **`XMUCampusBase`**；
   - 自动写入全部 7 个升级包的写实造价、月维护、学生容量（合计 `10,000 + 10,000 = 20,000`）、毕业率与文旅/健康增益；
   - 自动将 4 个静态配套子件（`XMUSongenLake`、`XMUSportsHalls`、`XMUJiannanWings`、`XMUNanputuoPagodas`）在 `(0, 0, 0)` 零偏移挂入对应升级包的 `ObjectSubObjects`（完全绕开官方编辑器手动点 `+` 触发 `NullReferenceException` 的 Bug！）；
   - 自动将 `XMUShimaoTwinTowers` 设为 `20×14` 格、删除多余 `BuildingTerraformOverride` 并挂好大半径自由放置！
3. 重开 CS2 编辑器核验 7 个升级按钮、补好中英双语本地化（已全部汇总在 `05_UI_Localization/Localization_{en-US,zh-HANS}.json` 共 **81 组双语词条**）→ 导出终极 **`XMUCampusBase.cok`**（归档至 `07_Build_Releases/v1.0.0/`）进沙盒点满 7 个升级验收！

---

## 三、`v1.0.0` 满级沙盒终验核对表
- [ ] 放置 `XMUCampusBase`（`104×92`，容量 `10,000`），点击建筑面板依次看到 **7 个升级图标**；
- [ ] 逐一点击 **U1 三校门 → U2 颂恩+芙蓉湖 → U3 体育建筑群 → U4 图书馆 → U5 建南大会堂 → U6 南普陀寺**：6 大固定升级**一键在对应真实方位精准自动长出**，0 穿模、0 路堵门、0 地面/水体/跑道闪烁，学生总容量稳步攀升至 **`20,000`**；
- [ ] 点击 **U7 世茂双子塔**：鼠标拖出 300m 双风帆地标，在演武海滨自由选址放下，重现「演武场望双子塔」经典天际线；
- [ ] 白天（`15:00`）全部 **193 处校园与古刹地物 + 3 校门 + 双子塔 0 白天自发光过曝**，全部中英文牌匾（「廈門大學」「图书馆」「頌恩樓」「明培体育馆」「王清明游泳館」「場弦上」「堂會大南建」「義成/安南/光南」「天王殿/南普陀/大雄寶殿/大悲殿/萬壽塔」「CONRAD/SHIMAO 世茂」）清晰锐利；
- [ ] 夜晚（`03:00`）全校 + 双子塔 `_Win` 原生视差窗自然点亮，芙蓉湖、放生池、化学湖与王清明屋顶露天泳池 `_Wtr` 水面泛光自然，`Player.log` 零本模组报错。
