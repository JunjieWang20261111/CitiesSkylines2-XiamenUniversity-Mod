# <项目名称> CS2 自定义资产模组 — 跨智能体协作交接与技术契约手册（HANDOFF · v1.0）

> **最后更新**：YYYY-MM-DD  
> **当前阶段**：`<Phase X / Milestone>`  
> **适用读者**：总协调智能体（Coordinator）、并行建造智能体（Builder A/B）及项目负责人。

---

## 1. 权威仓库、单一事实源与工具链

- **唯一权威 Git 仓库（必须纯英文路径！）**：`E:\work\Cities Skylines 2\Mod Development\<ProjectName>`（分支：`main`）
- **单一蓝图事实源（只读，严禁建造智能体私自修改）**：
  - `01_Reference_Design/<Blueprint>.json`（每栋建筑的 `cs2_x`、`cs2_z`、`rot_y_deg`、`poly_cs2`）
- **本地工具链**：
  - Cities: Skylines II (`v1.7.0f1+`)
  - Blender (`& "E:\Blender\blender.exe" -b -t 4 --factory-startup --python-exit-code 1 -P <script.py>`)
  - Python (`py`, NumPy + Pillow)
  - 技能校验器：`E:\SKILL\CitiesSkylines2自定义资产模组开发技能\scripts\validate_cs2_asset.py` & `audit_fbx_geometry.py`

---

## 2. 并行分工与严格目录所有权锁定表

> **零冲突铁律**：
> 1. 各建造智能体仅允许写入分配给自己的独占目录与脚本前缀；
> 2. 公共文件（`README.md`、`HANDOFF.md`、`.gitignore`、`05_UI_Localization/Localization_*.json`、`07_Build_Releases/`、`git commit/tag`）由总协调独占维护；
> 3. 各模块双语词条 JSON 写在各自 `Spec.md` 末尾，由总协调终审后统一合入。

| 阶段 | 负责方 | 资产内部名（严禁含 `_`） | CS2 挂载类型 | 核心内容与坐标原点 | 独占写入目录与脚本前缀 |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **Base** | Coordinator | `<Prefix>Base` | `BuildingPrefab` (`W×D` 格) | 主地块骨架 + 基础建筑 | `02_Blender_Models/Base/`、`04_ProjectFiles/<Prefix>Base/`、`06_Scripts/*_base_*.py` |
| **U1** | Builder A | `<Prefix>Upgrade1` | `BuildingExtensionPrefab`（固定位 `(0,0,0)`） | 扩展模块 1 | `02_Blender_Models/U1/`、`04_ProjectFiles/<Prefix>Upgrade1/`、`06_Scripts/*_u1_*.py` |
| **U2** | Builder B | `<Prefix>Landmark` | `Sub-Building`（自由摆，自身中心 `(0,0,0)`） | 配套地标建筑 | `02_Blender_Models/U2/`、`04_ProjectFiles/<Prefix>Landmark/`、`06_Scripts/*_u2_*.py` |

---

## 3. 游戏数值平衡契约

| 包名 | 资产名 | 核心容量/增益 | 建造成本 | 月维护费 | 唯一/限建规则 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Base** | `<Prefix>Base` | `...` | `₡...` | `₡...` | `UniqueObject = true`（如为独特建筑） |
| **U1** | `<Prefix>Upgrade1` | `+...` | `₡...` | `₡...` | `m_ForbidMultiple = true` |

---

## 4. 项目专属视觉材质与色温标定表（防多智能体色偏）

| 材质类别 | sRGB 基准主色 | Gloss (`MaskMap.A`) | Coat (`G`) | Metal (`R`) | 备注 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 主立面浅石材/抹灰 | `(210–228, 204–220, 190–206)` | `48–68` | `0` | `0` | 禁纯白 `255` 防过曝 |
| 主屋顶材料 | `(...)` | `...` | `...` | `0` | 标注是否允许冬季积雪 |
| 幕墙主贴图玻璃（配 `_Gls`） | `(38–48, 52–64, 64–76)` | `230–236` | `160–175` | `105–125` | 必须与 LOD0 `_Gls` 色温一致 |
| 高光泽 PBR 水面（禁用 `_Wtr`） | `(34–52, 86–104, 96–112)` | `246–248` | `245–248` | `14–20` | `SnowRemove = 255` + 波纹法线 |

---

## 5. 单包交付验收门禁（Done Definition）

- [ ] `01_Reference_Design/<Mod>_Spec.md` 含实测尺寸、LOD 数据及 `en-US`/`zh-HANS` 本地化 JSON；
- [ ] `06_Scripts/` 一键可复现生成贴图与 FBX（主网格 + `_LOD1` + `_LOD2` + 0 材质 `_Win`/`_Gls`，严禁 `_Wtr.fbx`）；
- [ ] `02_Blender_Models/<Mod>/previews/` 含 ≥ 4 张开启 `Backfacing -> Transparent` 背面剔除 Cycles QA 渲染图；
- [ ] 通过 `validate_cs2_asset.py --validate` → `0 error(s)`（含 `emis_max == 0`、`mask_B_max == 0`）；
- [ ] 通过 `audit_fbx_geometry.py` → Blender 顶点 `< 38,000`、`low_horiz == 0`、`down_horiz == 0`、2D SAT 共面 Z-fighting `0` 冲突。
