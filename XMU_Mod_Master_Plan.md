# 《城市：天际线 2》厦门大学教育建筑模组开发总规划（v3.0 终稿锁定版）

> **纯英文正式工作区**：`E:\work\Cities Skylines 2\Mod Development\School\XMU`（已初始化 Git 仓库 `main` 分支，彻底规避 CS2 导入器中文路径报错）  
> **目标游戏**：Cities: Skylines II（`v1.7.0f1`，官方 Asset Editor + Asset Importer 纯资产 `.cok` 路线）  
> **创作原则**：100% 从零原创｜方案 C 模块化校园套装｜贴近原版平衡性｜面向本地自用 + Paradox Mods + GitHub 发布

---

## 1. 全套工具链核验清单（全部已安装就绪 ✅）

| 类别 | 工具 | 实测路径与版本 | 状态 |
| :--- | :--- | :--- | :---: |
| **游戏与编辑** | Cities: Skylines II | `F:\SteamLibrary\steamapps\common\Cities Skylines II` (`v1.7.0f1`) | ✅ |
| **Mod 隔离管理** | Skyve for CS2 | `v1.4` | ✅ |
| **3D 建模** | Blender | `E:\Blender\blender.exe` (`v5.3.1`) | ✅ |
| **3D PBR 材质** | ArmorPaint | `E:\ArmorPaint\ArmorPaint.exe` | ✅ |
| **2D 贴图精修** | Adobe Photoshop 2026 | `D:\PS2026\...` (`v27.2`) | ✅ |
| **矢量图标** | Inkscape | `E:\Inkscape\bin\inkscape.exe` (`v1.4.4`) | ✅ |
| **参考图看板** | PureRef | `E:\PureRef\PureRef.exe` | ✅ |
| **版本控制** | Git for Windows | `E:\Git for Windows\cmd\git.exe` (`v2.56.1`) | ✅ |
| **自动化脚本** | Python + Pillow + NumPy | `Python 3.14.8` (`PIL 12.3.0`, `NumPy 2.5.4`) | ✅ |

**当前无需再安装任何额外软件！**

---

## 2. 已锁定的 6 里程碑模块化校园路线图

| 里程碑 | 资产内部名（严禁含下划线 `_`） | 建筑与范围 | CS2 挂载类型 | 建议地块（1格=8m） | 数值定位（对标原版平衡） | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| **M1（MVP）** | `XMUQunxianHall` + 独立 Prop `XMUTanKahKeeStatue` | **群贤楼主楼（现貌翠绿三川脊）+ 混合精修花岗岩广场/原生四季草坪 + 独立陈嘉庚铜像 Prop（路线A）**（正南预留 M2 校门槽位） | 主建筑 `BuildingPrefab` + 自定义 Prop | `12×12`（96m×96m） | 初始容量 **1,000**｜造价 **₡800,000**｜月维护 **₡55,000** | ✅ 已完成并实机验收通过（`.cok` 已归档至 `07_Build_Releases/M1_v0.1.0/`） |
| **M2（升级1）** | `XMUOldSouthGate` | **老“大南校门”**（白色花岗岩门柱 + 校名石碑） | 附着扩展 `BuildingExtensionPrefab` | 嵌入 M1 正门槽位 | 造价 **₡50,000**｜月维护 **₡2,000**｜校园吸引力 + 地标幸福度 | ⬜ 待启动 |
| **M3（升级2）** | `XMUYanwuField` | **演武场**（蓝色标准跑道 + 足球场 + 特色看台） | 独立子建筑 `Sub-Building` | `24×16`（192m×128m） | 容量 **+200**｜造价 **₡250,000**｜月维护 **₡8,000**｜大幅休闲健康与吸引力 | ⬜ 待启动 |
| **M4（升级3）** | `XMUJiannanAuditorium` | **建南大会堂**（爱奥尼柱廊 + 宏伟重檐歇山顶） | 独立子建筑 `Sub-Building` | `10×12`（80m×96m） | 容量 **+300**｜造价 **₡300,000**｜月维护 **₡15,000**｜显著提升学生毕业率 | ⬜ 待启动 |
| **M5（升级4）** | `XMUSongenBuilding` | **颂恩楼**（21 层嘉庚主楼） | 独立子建筑 `Sub-Building` | `12×12`（96m×96m） | 容量 **+1,000**｜造价 **₡450,000**｜月维护 **₡30,000**｜核心扩容教学与科研 | ⬜ 待启动 |
| **M6（升级5）** | `XMUShimaoTwinTowers` | **厦门世茂海峡大厦（世茂双子塔）**（300m 双风帆地标） | 独立子建筑 `Sub-Building` | `18×16`（144m×128m） | 造价 **₡1,200,000**｜月维护 **₡35,000**｜强力旅游吸引力与滨海地价加成 | ⬜ 待启动 |

> **总容量汇总**：M1~M5 全部教育建筑落成后总容量 **2,500 人**、教育维护费总计 **₡110,000/月**，与 CS2 原版 `University`（2,000 人 / ₡100K）及特种大学（3,000 人 / ₡120K）完美衔接；M6 作为可选滨海压轴地标升级，可在演武场外重现“演武场望双子塔”经典天际线。

---

## 3. 单资产标准 7 步工业化闭环

每个里程碑严格复用同一流水线：
1. **测绘建板（协作约定）**：由我列出所需视角清单，**由你自行搜集高清参考图**并放入对应照片目录，再由我核验覆盖度并整理精准长宽高与开间表；随后在 **PureRef** 排成参考看板。
2. **白模进游戏验比例**：用 `06_Scripts` 生成 1:1 比例白模 FBX + 占位贴图，直接导入 CS2 Asset Editor 放路边实测尺寸、朝向与高度。
3. **Blender 精模 + 子网格 + LOD**：
   - 公制 `1 单位 = 1 米`，原点在底面正中心，建筑正面朝向 **`-Y`**，导出前 `Ctrl+A` Apply All Transforms，法线全蓝，单网格顶点 `< 65,536`；
   - 拆分无材质子网格：`_Win`（视差窗户）、`_Gls`（透明玻璃，双面厚度）；
   - 制作 `LOD1`（<50% 面数）与 `LOD2`（远景极简剪影，UV 严格落在 `0–1` 且不重叠）。
4. **UV 与原创 PBR 贴图**：
   - Blender UV 展开 → **ArmorPaint** 3D 涂装花岗岩/嘉庚红瓦/风化 → **Photoshop 2026** 制作牌匾与 `_Emissive` 夜景；
   - 运行 `06_Scripts/pack_cs2_textures.py` 打包并校验官方 5 张 PNG（`_BaseColor` / OpenGL `_Normal` / `_MaskMap`[R金属·G清漆·B黑·A光滑度] / `_ControlMask`[RGB染色·A除雪] / `_Emissive`）。
5. **Asset Editor 组装**：Skyve 纯净 Playset 启动 → Asset Importer 指向 `E:\work\Cities Skylines 2\Mod Development\School\XMU\04_ProjectFiles` → 挂载原版大学/升级组件 → 布置原版树木/广场/路径 → 配置 Inkscape SVG 图标与 `en-US` + `zh-HANS` 本地化。
6. **沙盒实机验收**：验证建造、招生、教职工、升级附着、昼夜灯光、四季积雪、LOD 过渡与 `Player.log` 无报错。
7. **`.cok` 打包与双平台发布**：打包 `.cok` 归档至 `07_Build_Releases/` → 发布 **Paradox Mods** + 推送 **GitHub** Release。

---

## 4. 关键技术规范速查（CS2 官方 Asset Pipeline 实测校准版）

- **网格基准**：1 Blender 单位 = 1 米；1 CS2 地块格 = 8m × 8m；人物身高基准 = 1.8m。
- **资产命名铁律（实测排雷）**：**基础资产名绝对不能包含下划线 `_`**（必须用纯英文驼峰如 `XMUQunxianHall`）！下划线在 CS2 AssetPipeline 中是保留后缀分隔符，若写成 `XMU_QunxianHall_BaseColor.png`，游戏会把 `_QunxianHall` 误判为着色器属性后缀而**丢弃全部 5 张贴图**！
- **FBX 缩放与朝向铁律（实测排雷）**：CS2 官方 `FBXImporter` 默认内置 `"scale": 0.01`（按厘米单位解析 FBX 顶点）。在 Blender 导出 FBX 时必须使用：**`Apply Scalings = All Local`（脚本参数 `apply_scale_options='FBX_SCALE_NONE'`）+ 勾选 `Apply Transform`（`bake_space_transform=True`）+ `Scale = 1.0` + `-Z Forward / Y Up`**，使顶点以厘米写入（1m → 100），进游戏乘以 0.01 后精准还原 1:1 米数！**切勿使用 `FBX_SCALE_ALL`**（否则模型会缩成 1/100 蚂蚁大小）。
- **材质槽硬性规则**：
  - 主网格：必须且仅挂载 **1 个材质**，材质名与主网格名完全一致（如 `XMUQunxianHall`）。
  - 子网格（`_Win` / `_Wim` / `_Gls` / `_Gra`）：**禁止挂载任何材质**。
- **贴图硬性规则**：PNG 格式（512–4096px），文件名大小写严格匹配：
  - `<AssetName>_BaseColor.png`（RGB 反照率，A 不透明度）
  - `<AssetName>_Normal.png`（**OpenGL** 法线，+Y 向上）
  - `<AssetName>_MaskMap.png`（R=Metallic，G=Coat，B=纯黑，A=**Glossiness = 1 - Roughness**）
  - `<AssetName>_ControlMask.png`（R/G/B=染色变体，A=**除雪遮罩：白不积雪/黑正常积雪**）
  - `<AssetName>_Emissive.png`（RGB 夜间自发光）
- **开源协议**：全仓库采用宽松的 **MIT License**（见根目录 `LICENSE`）。
