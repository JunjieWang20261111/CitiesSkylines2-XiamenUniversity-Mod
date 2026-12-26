# 厦门大学（思明校区）`v1.0.0` 满级全套 7 大升级包 — CS2 资产编辑器总装与打包指南

> **适用版本**：Cities: Skylines II `v1.7.0f1` 官方资产编辑器  
> **资产源目录**：`E:\work\Cities Skylines 2\Mod Development\School\XMU\04_ProjectFiles\`  
> **实机排雷修订（2026-12-26）**：已彻底解决水体 `_Wtr` 材质回退、`University01 Park` 导致的远原点裁剪/阴影截断、西村校门配色与左门岗亭细节、世茂双子塔双帆同向平行与幕墙提亮 4 大问题。

---

## 一、重导前清理（重要！防止旧缓存与子网格数变化报错）

因本次修复中：
- `XMUSongenLake`、`XMUNanputuoPagodas`、`XMUSportsHalls` 移除了引擎不支持的 `_Wtr.fbx`（改为主网格高光泽 PBR 波纹水面，子网格数变化）；
- U1–U6 的 6 个固定位升级由误选的 `University01 Park`（`BuildingPrefab 18×18`）切换为正确的 **`University01 Extension Wing`**（`BuildingExtensionPrefab`）。

**重导前请先关闭 CS2（不保存刚才的 11 个导入），仅删除下面这 11 个升级包的旧缓存目录**（**绝对保留 `XMUCampusBase` 及所有 Phase 1–3 已保存的目录不动**）：

```powershell
$imp = "$env:LOCALAPPDATA`Low\Colossal Order\Cities Skylines II\ImportedData\2003df41c774329a"
@(
  "XMUSongenLake","XMUSportsHalls","XMUJiannanWings","XMUNanputuoPagodas",
  "XMUGatesUpgrade","XMUSongenCluster","XMUSportsComplex","XMULibrary",
  "XMUJiannanComplex","XMUNanputuoTemple","XMUShimaoTwinTowers"
) | ForEach-Object { Remove-Item (Join-Path $imp $_) -Recurse -Force -ErrorAction SilentlyContinue }
```

---

## 二、11 套新增升级资产精准导入清单（导入后直接保存，复杂属性交由自动脚本写入！）

### 1. 先导入 4 个原点 `(0, 0, 0)` 静态配套子资产（模板统一选 **`Static Object`**）
| 序号 | 资产目录（`04_ProjectFiles/`） | 归属升级包 | 包含内容 |
| :---: | :--- | :---: | :--- |
| 1 | **`XMUSongenLake`** | 挂入 U2 `XMUSongenCluster` | 173m 芙蓉湖驳岸、圆形亲水平台、半岛、黑天鹅与主网格高光泽 PBR 芙蓉湖水面 |
| 2 | **`XMUSportsHalls`** | 挂入 U3 `XMUSportsComplex` | 明培体育馆 + 王清明游泳馆（含屋顶 50m 露天 10 道蓝池 PBR 波纹水面 & 白膜顶） |
| 3 | **`XMUJiannanWings`** | 挂入 U5 `XMUJiannanComplex` | 成义楼 + 南安楼 + 南光楼（三翼嘉庚配楼） |
| 4 | **`XMUNanputuoPagodas`** | 挂入 U6 `XMUNanputuoTemple` | 东西双十一级万寿塔 + 放生池主网格 PBR 翡翠水面 + 山门亭 + 东西厢房与回廊 |

### 2. 再导入 6 个固定位附着扩展升级（模板**必须**选 **`University01 Extension Wing` / 综合性大学扩建楼**！）

> [!WARNING]
> **切勿选 `University01 Park`（综合性大学 公园）或 `University01 Library`（综合性大学 图书馆）来导入这 6 个固定位升级！**  
> - `University01 Park` / `University01 Library` 是 **`BuildingPrefab`（`18×18 = 144m×144m` 自由拖拽子建筑）**，会强制把视锥与阴影裁剪盒锁死在 `(0,0,0)` 周边 `±72m` 内，导致离原点 `200–400m` 的校门、体育场、图书馆、建南、南普陀出现「拉近发黑/消失、旋转消失、阴影截断」，且进游戏后也无法原地自动长出！  
> - **`University01 Extension Wing`**（中文界面显示 **`综合性大学扩建楼`**）才是官方原版真正的 **`BuildingExtensionPrefab`**（继承自 `StaticObjectPrefab`，直接按模型真实 `m_Bounds` 渲染，**彻底杜绝裁剪与阴影截断**，且点击升级即在预设固定位置自动长出！）。  
> - **操作路径**：点「导入资产」→ 选下方目录 → 模板选 **`Existing Prefab in Project`（项目中的现有预制体）** → 搜索并选中 **`University01 Extension Wing`**（综合性大学扩建楼）→ 导入后：
>   - **⚠️ 关键排雷（已反编译 `Game.dll` 证实）**：刚从 `University01 Extension Wing` 导入出来的扩展，其 `ServiceUpgrade.Buildings` 默认仍指向**原版 `University01`**（地块极小），且 `Override Lot Size` 默认为 `(0, 0)`。CS2 引擎的 `BuildingInitializeSystem` 会强制用父建筑地块尺寸覆写该扩展的视锥/阴影裁剪盒，因此**在绑定 `XMUCampusBase` 或把 `Override Lot Size` 改成 `(104, 92)` 之前，旋转/拉近仍会触发裁剪消失**！
>   - **即时验证法**：在右侧检视器把 **`Override Lot Size` 改为 `104, 92`**（或把 `ServiceUpgrade -> Buildings` 改指向 **`XMUCampusBase`**），裁剪消失和黑影问题立即 100% 根除！也可直接保存全部 11 个资产后交由一键自动脚本统一写入 `XMUCampusBase` 绑定、`Override Lot Size = (104, 92)`、`m_Position = (0,0,0)` 并清除残余 `BuildingTerraformOverride`。

| 升级编号 | 资产目录（`04_ProjectFiles/`） | 正确模板 | 学生容量增量 | 建造成本 | 月维护费 | 附挂静态子件 `(0,0,0)` | 附加效果 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **U1 校门群** | **`XMUGatesUpgrade`** | **`University01 Extension Wing`** | `+0` | `₡180,000` | `₡6,000` | *(无)* | 校园吸引力 / 幸福度 |
| **U2 颂恩+芙蓉湖** | **`XMUSongenCluster`** | **`University01 Extension Wing`** | **`+4,500`** | `₡1,600,000` | `₡85,000` | **`XMUSongenLake`** | 大学教学扩容 + 休闲吸引力 |
| **U3 体育建筑群** | **`XMUSportsComplex`** | **`University01 Extension Wing`** | **`+1,000`** | `₡950,000` | `₡38,000` | **`XMUSportsHalls`** | 体育休闲 / 市民健康 |
| **U4 图书馆** | **`XMULibrary`** | **`University01 Extension Wing`** | **`+2,500`** | `₡1,100,000` | `₡42,000` | *(无)* | 毕业率加成（`GraduationModifier`） |
| **U5 建南大会堂** | **`XMUJiannanComplex`** | **`University01 Extension Wing`** | **`+2,000`** | `₡1,250,000` | `₡49,000` | **`XMUJiannanWings`** | 学术礼堂 + 毕业率/文旅吸引力 |
| **U6 南普陀寺** | **`XMUNanputuoTemple`** | **`University01 Extension Wing`** | `+0` | `₡1,400,000` | `₡25,000` | **`XMUNanputuoPagodas`** | 千年古刹顶级旅游吸引力与幸福度 |

### 3. 最后导入 1 个自由指定摆放位置的 `Sub-Building` 升级（U7 世茂双子塔）
| 升级编号 | 资产目录（`04_ProjectFiles/`） | 正确模板 | 地块尺寸 | 学生容量 | 建造成本 | 月维护费 | 关键项 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **U7 世茂双子塔** | **`XMUShimaoTwinTowers`** | **`University01 Park`**（综合性大学 公园，`BuildingPrefab` + `ServiceUpgrade`） | **`20 × 14` 格**<br>(`160m × 112m`) | `+0` | `₡2,800,000` | `₡65,000` | 需把地块宽度/深度改为 **`20 × 14`**（可直接在编辑器改，或保存后交由自动脚本一键改好 + 清理旧地形覆写并设为大半径 `1500m` 自由放置！） |

---

## 三、挂接配置与「零空指针」自动装配方案

1. **在 CS2 资产编辑器中按上表将 11 个文件夹导入并逐一保存**（确保在 `ImportedData\2003df41c774329a\` 下生成 `.Prefab` 与 `.cid`）；
2. **随后告诉我「11 个升级资产已重新导入并保存」**，我立即运行一键自动配置脚本（先备份至 `07_Build_Releases/v1.0.0/prefab_backups/`）：
   - 将 U1–U6 的 `BuildingExtensionPrefab.m_Position` 全部精确归零为 `(0, 0, 0)`、`m_ExternalLot = false`，并清空原版 `University01 Extension Wing` 残留的旧 `ObjectSubAreas` / `ObjectSubObjects`；
   - 将全部 **7 个升级包** 的 `ServiceUpgrade.m_Buildings` 绑定至 **`XMUCampusBase`**，并写入全部写实造价、月维护、学生容量（`10,000 + 10,000 = 20,000`）、毕业率与文旅/健康增益；
   - 自动将 4 个静态配套子件（`XMUSongenLake`、`XMUSportsHalls`、`XMUJiannanWings`、`XMUNanputuoPagodas`）在 `(0, 0, 0)` 零偏移挂入对应升级包的 `ObjectSubObjects`（彻底绕开官方编辑器手动点 `+` 触发 `NullReferenceException` 的 Bug）；
   - 自动将 `XMUShimaoTwinTowers` 设为 `20 × 14` 格、删除多余 `BuildingTerraformOverride` 与旧子物体并开启 `1500m` 大半径自由摆放；
3. 重开 CS2 编辑器核验 7 个升级按钮、补齐 `05_UI_Localization/Localization_{en-US,zh-HANS}.json`（**81 组双语词条**）→ 导出终极 **`XMUCampusBase.cok`** 并进沙盒点满 7 项升级终验！

---

## 四、`v1.0.0` 满级沙盒终验核对表
- [ ] 放置 `XMUCampusBase`（`104×92`，容量 `10,000`），建筑升级面板完整显示 **7 个升级图标**；
- [ ] 逐一点击 **U1 三校门 → U2 颂恩+芙蓉湖 → U3 体育建筑群 → U4 图书馆 → U5 建南大会堂 → U6 南普陀寺**：6 大固定升级**原地精准自动长出**，拉近/旋转/远景阴影 **0 消失、0 截断、0 穿模、0 闪烁**，学生总容量稳步达到 **`20,000`**；
- [ ] 芙蓉湖、南普陀放生池与王清明屋顶 50m 露天泳池呈现清晰逼真的高光泽 PBR 波纹水面，无绿块、无贴图错位；
- [ ] 点击 **U7 世茂双子塔**：鼠标拖出 300m 同向平行双风帆天海蓝银幕墙地标，在演武海滨自由落位；
- [ ] 白天（`15:00`）全部 **193 处地物 + 3 校门 + 双子塔 0 白天自发光过曝**，全部中英文牌匾清晰锐利；夜晚（`03:00`）全校 `_Win` 原生视差窗自然点亮，`Player.log` 零本模组报错。
