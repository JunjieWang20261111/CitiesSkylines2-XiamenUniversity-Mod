# 《城市：天际线 2》（Cities: Skylines II）自定义资产模组开发实战经验手册

> **适用版本**：Cities: Skylines II `v1.7.0f1+`（官方 Asset Editor + Asset Importer 纯资产 `.cok` 路线，零 C# 代码依赖）  
> **技术栈**：Python 3.12+（NumPy / Pillow）+ Blender 4.x/5.x（命令行无头建模 + Cycles 单面剔除质检）+ Inkscape（矢量 UI 图标）+ Git  
> **核心理念**：代码化建模与贴图（100% 可复现、零手工返工）+ 自动化门禁质检 + 脚本化 Prefab/双语/绿化装配 + 单一自包含 `.cok` 交付

---

## 第一章：工具链环境与仓库初始化

### 1.1 推荐本地工具链
- **Blender**（如 `E:\Blender\blender.exe`）：负责程序化无头建模、LOD1/LOD2 自动生成、FBX 导出与 Cycles 背面剔除预览图渲染；
- **Python 3.12+**（Windows 推荐用 `py` 调用，已装 `numpy`、`pillow`）：负责蓝图处理、程序化 2K/4K 5 贴图 PBR 生成、Odin `.Prefab` 与二进制 `.loc` 自动化装配及 `.cok` 审计；
- **Inkscape**（命令行 `inkscape.com`）：将矢量 SVG 渲染为 `128×128` / `256×256` 透明底菜单图标；
- **Git**：务必使用纯英文仓库路径（**严禁把 `04_ProjectFiles` 放进中文目录**，CS2 导入器会在非 ASCII 路径报错），并配置 GitHub 匿名邮箱（`noreply`）避免推送触发 `GH007` 隐私拦截。

### 1.2 标准项目骨架
新建任何 CS2 建筑模组项目时，直接套用以下目录结构与 `resources/` 下的模板文件：

```text
<ProjectName>/
├── README.md                          # 项目简介、预览图与源码一键复现命令
├── HANDOFF.md                         # 多智能体协作与技术契约（复制自 resources/HANDOFF.template.md）
├── .gitignore                         # 排除 .cok / 备份 / 原始参考图（复制自 resources/project_gitignore.template）
├── 01_Reference_Design/               # 测绘底图、机器可读蓝图 JSON、建筑规格书与参考图
├── 02_Blender_Models/                 # 各建筑 .blend、指标 JSON 与 Cycles 预览图
├── 03_Texture_Sources/                # 源图、Atlas JSON、Relief 高度图
├── 04_ProjectFiles/<AssetName>/       # 纯英文无下划线！直接对接 CS2 Asset Importer
├── 05_UI_Localization/                # SVG/PNG 图标 + 中英本地化 JSON
├── 06_Scripts/                        # 蓝图/贴图/建模/Prefab 装配脚本
└── 07_Build_Releases/<version>/       # 正式 .cok(.gitignore)、SHA-256 与 RELEASE_NOTES.md
```

---

## 第二章：项目规划与“先蓝图、再白模、后精雕”节奏

### 2.1 三类体量的架构选择
1. **单体标志建筑**（如独栋古建、博物馆、雕像）：直接 1 个 `BuildingPrefab` + 1 套 2K 5 贴图 + `_Win`/`_Gls` + LOD1/2；
2. **中型综合体**（如火车站、大型医院、综合体育馆）：1 个主 `BuildingPrefab` + `2–5` 个同原点 `(0,0,0)` `StaticObjectPrefab` 伴生体 + `1–3` 个可选升级；
3. **巨型校园 / 园区 / 港区**（如整座大学、古城片区）：
   - **主建筑骨架（`BuildingPrefab`）**：确定总地块大小（如 `104×92` 格），承载硬质路网/广场/围墙、原生树木及全部基础建筑；
   - **3 级资产库**：Tier 1 核心英雄精模（独立 2K 贴图）+ Tier 2 半定制特色群（按区合包共享 2K Atlas）+ Tier 3 标准化母版片区群（共享风格 Trim Sheet 烘焙至世界原点）；
   - **模块化升级**：紧贴主地块的升级用 **固定位 `BuildingExtensionPrefab`**（点击即在精确相对位置自动长出），园区外围大型地标用 **自由摆放 `Sub-Building`**（如 1500m 内自由拖拽放置）。

### 2.2 大型园区必走 Phase 0：蓝图 JSON + 色块白模实机验尺度
千万不要一上来就精雕几十栋楼！先走完两步：
1. 基于 OSM/测绘底图生成唯一机器可读蓝图 JSON（固化每栋楼的 `cs2_x`、`cs2_z`、`rot_y_deg`、`poly_cs2` 并通过 SAT 零碰撞检查）；
2. 用脚本一键导出超轻量色块白模导入 CS2 沙盒，先实机确认**总地块尺度、南/北接路朝向、主席台/大门方向、地形平整观感**完全满意，再正式投入精雕（验收完毕进入正式发版前，务必将旧白模移出 `ImportedData`，避免残留在建造菜单中）。

---

## 第三章：PBR 5 贴图与 Blender 无头建模核心规范

### 3.1 CS2 5 贴图通道速查表（全套必须统一 `2048×2048` 或 `4096×4096`）

| 文件后缀 | 模式 | 通道定义与实机铁律 |
| :--- | :---: | :--- |
| `_BaseColor.png` | RGBA | RGB 漫反射反照率（浅石材忌用纯白 `255`，压在 `210–236` 防白日过曝），`A = 255` 不透明 |
| `_Normal.png` | RGB | **OpenGL `+Y` 法线**（若源图是 DirectX 需翻转 G 通道；程序化高度场直接用 `(-dx, dy, 1)`） |
| `_MaskMap.png` | RGBA | `R = Metallic`、`G = Coat`、**`B = 0`（严禁非零）**、`A = Glossiness = 1 - Roughness` |
| `_ControlMask.png` | RGBA | `RGB = 0`（不启用随机染色）、`A = SnowRemove`（`255` = 屋檐内/门廊/水体/牌匾不积雪，`0` = 室外屋顶可积雪） |
| `_Emissive.png` | RGB | **⚠️ 强制 100% 纯黑 `(0, 0, 0)`（`emis_max == 0`）**！杜绝白天常亮过曝，夜景亮窗全交 `_Win.fbx` |

> **图集护城河技巧**：若使用 Trim Sheet / 图集，每个图块向四周外扩 `8px` 边缘像素（gutter dilation），并把图集默认背景色设成主材质平均色，彻底杜绝远景 Mipmap 黑边或渗色。

### 3.2 水体、玻璃幕墙与反闪烁三大实战法则
1. **水体不用 `_Wtr.fbx`**：在 `v1.7.0f1` 中直接将湖面、池面、屋顶泳池做到主网格（LOD0/1/2）上，赋予专用波纹法线 + `Metallic 14–20 / Coat 245–248 / Glossiness 246–248 / SnowRemove 255` 的高光泽 PBR 水面材质；
2. **玻璃幕墙防拉远变色**：`_Gls.fbx`（零材质外皮）与 `_Win.fbx`（零材质夜间亮窗）只在 LOD0 显示，LOD1/LOD2 会退回纯主材质。因此挂了 `_Gls` 的幕墙建筑，主贴图 `_BaseColor` 必须同步调成深色高金属高光泽玻璃色调（例如深钢蓝灰 `RGB(40,54,66)` + `metal=118, coat=168, gloss=234`），确保拉远拉近零色差；
3. **双层反闪烁（防地形 + 防墙面共面）**：
   - 不做 `Z = 0` 假草坪；硬质地面、广场、跑道、池底全抬升至 `Z ≥ 0.120m`（层差 `≥ 2.5cm`）配 `Z = 0` 落地侧裙；
   - 嵌套墙体（如红砖核与端部石柱框架）必须提前缩进 `≥ 0.05–1.5m`，严禁两面落在同一精确坐标。

### 3.3 单面剔除 Cycles QA 与导入前自动化门禁
每个资产脚本末尾建议自动渲染 ≥ 4 张开启 `ShaderNodeNewGeometry.Backfacing -> Transparent BSDF` 的 Cycles 预览图（正面、斜角、背面/牌匾特写、顶视蓝图对齐），并在通知用户导入前强制执行本技能内置双质检脚本：
1. `py scripts/validate_cs2_asset.py --validate --name <AssetName> --dir <AssetDir>`（强制 `0 error(s)`）；
2. `& "E:\Blender\blender.exe" -b --factory-startup --python-exit-code 1 -P scripts/audit_fbx_geometry.py -- --dir <AssetDir> --name <AssetName>`（核查顶点数 `< 50k`、材质槽、`low_horiz == 0`、`down_horiz == 0` 与 2D SAT 共面重叠）。

---

## 第四章：CS2 资产编辑器导入与脚本一键总装

### 4.1 编辑器导入模板对照表（只做几何/贴图编译，别在编辑器里手工点几百个子物件！）

| 资产角色 | CS2 导入器预制预设 | 现有预设模板 | 备注 |
| :--- | :--- | :--- | :--- |
| **主建筑**（如大学/车站） | `Existing Prefab in Project` | 对应原版主建筑（如 `University01`） | 保留游戏功能骨架，其余数值与子物件交给脚本写入 |
| **固定位扩展升级** | `Existing Prefab in Project` | **对应扩展模板**（如 `University01 Extension Wing`） | **严禁选 `Park`/`Library`**！防旋转消失裁剪 |
| **校外自由摆子建筑** | `Existing Prefab in Project` | 如 `University01 Park`（`BuildingPrefab`） | 脚本改自身地块与 `MaxPlacementDistance` |
| **静态伴生体 / 道具 / 片区群** | `Static Object`（静态物体） | 留空 | 挂入主建筑或升级包的 `ObjectSubObjects` |

> 若某资产修改后重导遇到 `RenderPrefab.GetSurfaceAsset IndexOutOfRangeException`，关掉 CS2 后删除 `ImportedData\<AccountHash>\<AssetName>\` 文件夹及同级散落 `<AssetName>_*` 文件再干净重导即可。

### 4.2 自动化装配四件套（改盘前务必关闭 CS2！）
1. **备份原 `.Prefab`** 到项目 `07_Build_Releases/<ver>/prefab_backups/`（严禁留在 `ImportedData` 内）；
2. **安装矢量 UI 图标**：Inkscape 生成 `128×128` PNG + 独立 32 位 `.png.cid` 放入 `ImportedData\TextureAssets\`，在 `UIObject.m_Icon` 写入 `"assetdb://global/<cid>"`；
3. **写入原生植被绿化**：用 `scripts/extract_native_guids.py` 查原版树种 `UnityGUID`，在 Blender 中用全园区 FBX 的 3D BVHTree 自动算出零穿模坐标并附加到 `ObjectSubObjects`；
4. **写入严格 Odin `.Prefab` 与二进制双语 `.loc`**：
   - 主建筑加 `Game.Prefabs.UniqueObject`（若为唯一地标）；
   - 固定位升级设 `m_Position=(0,0,0)`、`m_OverrideLotSize=(主地块宽, 主地块深)`、`m_ForbidMultiple=true`、`ServiceUpgrade.m_Buildings=[主建筑CID]`，剔除 `BuildingTerraformOverride`；
   - 用 `scripts/write_cs2_loc.py` 生成 `en-US.loc` 与 `zh-HANS.loc`（升级包必含 `UPGRADE_NAME`/`UPGRADE_DESCRIPTION`）；
   - 全目录 `.cid` 查重 + 悬空引用检查通过后，重启 CS2 进入沙盒实机终验！

---

## 第五章：单一 `.cok` 统一打包、审计与双平台发布

### 5.1 编辑器构筑统一 `.cok` 黄金流程
1. 清理 `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\.packages\` 中的旧版测试 `.cok`；
2. 打开 CS2 资产编辑器，在左侧资产列表搜索已保存好的**主资产**并将其 **「添加至工作空间并编辑预设」**（**千万不要点重新导入！**）；
3. 打开 **「构筑数据包」（Build Package）** 面板，在 **`ADD ASSETS`**（过滤器 `PrefabAsset, -RenderPrefab`）中逐一加入全部顶层升级 Prefab（其伴生体、定制图标与双语 `.loc` 会被自动递归拉入）；
4. 点击 **`构筑数据包`**，等待打包完毕；打包后自动弹出的 **`上传资产`** 面板仅用于发布 Paradox Mods，本地归档可直接点右上角 `×` 关闭。

### 5.2 `.cok` 内部审计、GitHub 开源归档与 Paradox Mods 发布
1. **解压级完整性校验**：运行 `py scripts/audit_cok_package.py --cok <file.cok> --expect <AssetList> --forbid <OldMassing>`，确认全部 Prefab、图标 PNG、双语 `.loc` 100% 在包内，并记录精确字节数与 SHA-256；
2. **GitHub 归档与打标**：将 `.cok` 归档到 `07_Build_Releases/<ver>/`（由 `.gitignore` 排除，发 GitHub Release 时以附件上传），写好 `RELEASE_NOTES.md`，按里程碑分批推送至 `origin main` 并推送注释标签（如 `v1.0.0`）；
3. **Paradox Mods 发布与防本机冲突**：
   - 在 **`上传资产`** 面板填入中英标题、简短描述、完整描述、GitHub 链接、1 张封面缩略图与 4–6 张游戏实机截图，点 `提交` 即可；
   - ⚠️ **本机订阅自己发布的模组前**，务必移走或备份 `.packages\` 里的本地 `.cok` 与 `ImportedData` 里的未打包开发文件，防止相同 CID 双重加载冲突。
