---
name: CitiesSkylines2自定义资产模组开发技能
description: >-
  End-to-end engineering workflow for developing 100% original, pure-asset (.cok, zero C# code)
  custom building, landmark, university campus, transit hub, or multi-upgrade mods for
  Cities: Skylines II (v1.7.0f1+) using procedural Python PBR + Blender headless modeling +
  single-sided Cycles QA + automated OdinSerializer Prefab/Icon/Localization/Foliage wiring +
  .cok package verification and GitHub/Paradox Mods release. Use whenever the user asks to
  plan, model, texture, validate, import, debug, package, or publish any Cities: Skylines II
  custom building or multi-building asset mod, or to set up a multi-agent CS2 asset pipeline.
---

# Cities: Skylines II 自定义资产模组开发技能

本技能沉淀自大型全校级纯资产模组（31 套资产、193 栋建筑、7 大升级、230 棵原生棕榈树、250 MB 自包含 `.cok`）的完整实机踩坑与工程化经验，适用于任何《城市：天际线 2》（Cities: Skylines II）**单体地标建筑、建筑群、巨型校园/园区/枢纽及多升级扩展包**的全周期开发。

- 完整人类可读中文操作手册：[CitiesSkylines2自定义资产模组开发实战经验手册.md](./CitiesSkylines2自定义资产模组开发实战经验手册.md)
- 引擎底层 14 条排雷铁律（含 `Game.dll` IL 与 `.Surface` 实证）：[references/cs2_engine_pitfalls_and_laws.md](./references/cs2_engine_pitfalls_and_laws.md)
- 架构选型与多智能体零冲突协作契约：[references/architecture_and_multi_agent_contract.md](./references/architecture_and_multi_agent_contract.md)
- Odin `.Prefab` / 二进制 `.loc` / 图标 CID / 原生树 `UnityGUID` 规范：[references/prefab_odin_loc_icons_foliage.md](./references/prefab_odin_loc_icons_foliage.md)

---

## 一、12 条不可违背的 CS2 `v1.7.0f1+` 硬性红线（Hard Rules）

1. **纯英文无下划线命名与纯 ASCII 路径**：`04_ProjectFiles/<AssetName>/` 下基础资产名**绝对禁止含下划线 `_`**（必须 PascalCase，如 `MyLandmarkHall`），且全路径必须纯 ASCII，否则 CS2 AssetPipeline 会误把 `_` 后内容当着色器后缀导致贴图丢失。
2. **Blender FBX 导出铁律**：公制 `1u = 1m`，正面朝 `-Y`，严格使用 `global_scale=1.0`, `apply_unit_scale=True`, `apply_scale_options='FBX_SCALE_NONE'`, `axis_forward='-Z'`, `axis_up='Y'`, `bake_space_transform=True`（**禁止 `FBX_SCALE_ALL`**）。导出至 Unity 左手系映射：`Unity (X, Y, Z) = (-bx, +bz, -by)`，`Unity RotY = -Blender RotZ`。
3. **单网格顶点数与拆分上限**：单 FBX 主网格 Blender 顶点严控 `< 38,000`（保证 Unity 裂点后 `< 50,000`，远离 65,535 硬上限）；超限大包拆为 1 个主资产 + 同原点 `(0,0,0)` 静态伴生体（无下划线），挂入 `ObjectSubObjects`。
4. **材质槽与特殊子网格规则**：主网格与 `_LOD1`/`_LOD2` **仅限 1 个与资产同名的材质**；`_Win.fbx`（视差发光窗）与 `_Gls.fbx`（反射透明玻璃）**必须 0 材质（`len(materials) == 0`）**。
5. **严禁使用 `_Wtr.fbx`**：CS2 `v1.7.0f1` 官方导入器无 `_Wtr` 水面着色器，会回退成普通不透明材质并错贴父贴图。水体（湖泊/水池/泳池）一律做在主网格（LOD0/1/2）上，用高光泽 PBR 波纹水面（`Metallic 14–20, Coat 245–248, B=0, Glossiness 246–248, SnowRemove=255` + 多尺度 OpenGL 法线）。
6. **强制零自发光（`emis_max == 0`）与昼夜灯光**：CS2 默认给非黑 `_Emissive.png` 加 `DecorativeLight (34)` + `Intensity=5.0` 造成白天 24 小时白块过曝。所有建筑 `_Emissive.png` 必须 **100% 纯黑 `(0,0,0)`**；全部夜间亮窗交由零材质 `_Win.fbx` 原生昼灭夜亮着色器驱动；牌匾字靠高对比度 `_BaseColor` + 阴刻投影 + 金属度呈现。
7. **反地形 Z-Fighting 与反共面闪烁**：
   - 绝对禁止在 `Z = 0.000m` 铺假草坪或平坦硬质面；开放草坪留空由原生游戏地表渲染；
   - 所有路面/广场/跑道/池底抬升至 `Z ≥ 0.120m`（层差 `≥ 2.5cm`）并加 `Z = 0` 落地裙边，强制 `low_horiz(< 0.10m) == 0` 且 `down_horiz == 0`；
   - 交付前必须跑 `./scripts/audit_fbx_geometry.py` 做 **2D SAT 共面检测**，消灭同平面双墙闪烁。
8. **LOD0 `_Gls` 与 LOD1/LOD2 色温一致**：CS2 官方与第三方资产的 `_Gls`/`_Win` **仅存在于 LOD0**。若幕墙建筑挂了 `_Gls.fbx`，主材质 `_BaseColor` 与 `_MaskMap` 必须校准为与 `_Gls` 一致的深色高反射玻璃质感（避免拉远切入 LOD1/LOD2 后露出浅色漫反射贴图导致整楼突兀变色）。
9. **固定位扩展升级裁剪盒铁律**：点击即在预设相对位置自动长出的固定位扩展升级，导入时必须选用 **`BuildingExtensionPrefab` 模板**（如 `University01 Extension Wing`），并设置 `m_Position = (0,0,0)`、`ServiceUpgrade.m_Buildings = [主建筑]`、`m_OverrideLotSize = 主建筑地块尺寸` 且删除模板残留 `BuildingTerraformOverride`，否则旋转视图会触发小盒子视锥/阴影裁剪导致建筑消失或黑影。
10. **单面背面剔除 Cycles QA 门禁**：交付导入前必须用 Cycles 开启 `Backfacing -> Transparent BSDF` 渲染 ≥ 4 视角 QA 图，人工目视核验 0 破洞、0 反面、0 牌匾截字、0 穿模。
11. **修改外部 `.Prefab` 或清缓存前必须关游戏**：CS2 在内存中缓存已加载 Prefab；任何脚本改写 `ImportedData` 或删旧导入目录（修复 `RenderPrefab.GetSurfaceAsset` 越界报错）前，须确保玩家**关闭 CS2（不点保存）后再重启生效**。
12. **统一打包 `.cok` 必须手动加入升级包**：因 CS2 依赖箭头为 `升级包 -> 主建筑`，构筑包含升级包的单一 `.cok` 时，必须在主建筑打包面板的 **`ADD ASSETS`** 中逐一添加全部顶层升级 Prefab，构筑后必须跑 `./scripts/audit_cok_package.py` 解压级核验。

---

## 二、标准项目目录结构（纯英文路径）

```text
<ProjectName>/
├── README.md                        # 项目总览与源码一键复现命令
├── HANDOFF.md                       # 跨智能体协作契约（见 resources/HANDOFF.template.md）
├── .gitignore                       # 排除 .cok / 备份 / 原始参考图（见 resources/project_gitignore.template）
├── 01_Reference_Design/             # 规格书、OSM/测绘底图、机器可读蓝图 JSON、参考图（不入库）
├── 02_Blender_Models/               # 按模块分目录存放 .blend、Metrics JSON 与 Cycles QA 预览图
├── 03_Texture_Sources/              # 2K/4K 源图、Atlas JSON、Heightmap
├── 04_ProjectFiles/<AssetName>/     # 严格无下划线！含 .fbx、_LOD1/2、_Win/_Gls、5 张 PNG、settings.json
├── 05_UI_Localization/              # 矢量 SVG/128/256 PNG 图标 + Localization_{en-US,zh-HANS}.json
├── 06_Scripts/                      # 蓝图生成、纹理生成、Blender 建模、Prefab/Loc/绿化自动配置脚本
└── 07_Build_Releases/<version>/     # 归档 .cok(.gitignore)、SHA-256 与 RELEASE_NOTES.md
```

---

## 三、端到端 7 阶段标准化执行流程

### Stage 0：需求对齐与架构锁定
1. 明确项目体量（单体地标 / 建筑群 / 大型园区+多升级），按 [references/architecture_and_multi_agent_contract.md](./references/architecture_and_multi_agent_contract.md) 确定：
   - 地块规格（1 格 = `8m`，正面接路侧为 CS2 `+Z` / Blender `-Y`）；
   - 是否启用 **骨架主建筑 + 3 级资产库（Tier 1 英雄精模 / Tier 2 半定制 / Tier 3 共享母版）**；
   - 哪些模块放基础包、哪些做 **固定位扩展（`BuildingExtensionPrefab`）**、哪些做 **自由摆放子建筑（`Sub-Building`）**；
   - 唯一建造（`UniqueObject`）、容量/成本/维护等游戏数值契约。
2. 如为大园区/多建筑项目，先建立**单一机器可读蓝图 JSON**（每栋楼的精确坐标、旋转、轮廓多边形与碰撞检查）并制作极简色块白模导入 CS2 验证尺度与接路朝向（Phase 0 门禁）。
3. 如启用多智能体并行开发，立即按 [resources/HANDOFF.template.md](./resources/HANDOFF.template.md) 锁定严格独占目录与统一材质色温表。

### Stage 1：实景参考采集与规格定稿
- 为每栋 Tier 1 精模或升级包收集正立面、背立面、屋顶俯视、牌匾/铭文特写参考图并由用户审核；
- 在 `01_Reference_Design/<Module>_Spec.md` 固化长宽高、层数、屋顶形制、牌匾文字（注意古建右读顺序）、LOD 预算及中英双语词条 JSON。

### Stage 2：程序化 5 贴图 PBR 生成（2K/4K 统一分辨率）
- 用 Python（NumPy + Pillow）生成确定性、可复现的 5 张 PNG（`_BaseColor` RGBA、`_Normal` OpenGL `+Y` RGB、`_MaskMap` `R=Metal/G=Coat/B=0/A=Gloss` RGBA、`_ControlMask` `A=SnowRemove` RGBA、`_Emissive` 全黑 RGB）；
- 图集块四周向外扩展 8px 护城河（gutter dilation）防止远景 Mipmap 渗色；
- 用 [resources/settings.template.json](./resources/settings.template.json) 生成 10 条 `sharedAssets` 供 `_LOD1`/`_LOD2` 复用贴图。

### Stage 3：Blender 无头建模、LOD 生成与单面剔除 QA
- 用 `& "E:\Blender\blender.exe" -b -t 4 --factory-startup --python-exit-code 1 -P <build_script.py>` 生成：
  - 主网格（`LOD0`）、`_LOD1`（面数 `< 48%`）、`_LOD2`（远景剪影，单体 `< 300` 面 / 大组团 `< 1,500` 面）；
  - 零材质 `_Win.fbx`（外偏墙面 `5–6cm`）与必要的 `_Gls.fbx`；
- 渲染 ≥ 4 张开启 `Backfacing -> Transparent BSDF` 的 Cycles QA 预览图，**必须用 `read_file` 逐张目视审查**后才允许交付。

### Stage 4：导入前双脚本自动化质检（硬门禁）
在通知用户打开 CS2 编辑器前，对每个新/改资产**必跑**以下两条命令，强制 `0 error(s)`：

```powershell
# 1. 贴图命名/ASCII/分辨率/B通道全黑/零自发光/settings.json 校验
py "<skill-dir>\scripts\validate_cs2_asset.py" --validate --name "<AssetName>" --dir "<AssetDir>"

# 2. Blender 几何体检：顶点数上限、材质槽、low_horiz==0、down_horiz==0、2D SAT 共面 Z-fighting 扫描
& "E:\Blender\blender.exe" -b --factory-startup --python-exit-code 1 -P "<skill-dir>\scripts\audit_fbx_geometry.py" -- --dir "<AssetDir>" --name "<AssetName>"
```

### Stage 5：CS2 资产编辑器导入与脚本一键装配
1. **用户在 CS2 编辑器中导入基础网格（仅负责编译 `.Geometry` / `.Surface` / `.Texture`）**：
   - 主建筑：选 `Existing Prefab in Project` → 对应原版模板（如 `University01`）；
   - 固定位扩展升级：选 `Existing Prefab in Project` → 对应扩展模板（如 `University01 Extension Wing`）；
   - 自由摆放子建筑：选 `Existing Prefab in Project` → 如 `University01 Park`；
   - 静态子建筑/伴生体/道具：选 `Static Object`（无需模板）；
   - 全部点击保存后**关闭 CS2**。
2. **智能体一键自动化装配（替代手工繁琐点击）**：
   - **矢量菜单图标**：Inkscape 导出 `128×128` RGBA PNG → 安装至 `ImportedData\TextureAssets\` 配独立 32 位 hex `.png.cid` → 在 `UIObject.m_Icon` 绑定 `"assetdb://global/<cid>"`；
   - **原生植被绿化**：用 `./scripts/extract_native_guids.py` 从 `resources.assets` 提取原版树种 `UnityGUID`，在 Blender 中加载全部建筑 FBX 的 3D BVHTree 生成防穿模坐标并写入 `ObjectSubObjects`（锁定 `m_PreserveAge = true`）；
   - **中英双语本地化**：用 `./scripts/write_cs2_loc.py` 生成字节精确的 `en-US.loc` 与 `zh-HANS.loc`（升级包必含 `UPGRADE_NAME` / `UPGRADE_DESCRIPTION`）；
   - **Prefab 自动化写入**：先备份原 `.Prefab` 到 `ImportedData` 外部，再用严格 OdinSerializer JSON 写入地块、唯一性（`UniqueObject`）、`ServiceUpgrade`、`m_OverrideLotSize`、`ObjectSubObjects` 等，最后执行全库 `.cid` 零重复零悬空审计。

### Stage 6：实机验收与高频排障速查
- **重启游戏验证**（改写磁盘 `.Prefab` 后必须先关游戏再开）；
- 遇以下现象直接查 [references/cs2_engine_pitfalls_and_laws.md](./references/cs2_engine_pitfalls_and_laws.md)：
  - 导入报错 `RenderPrefab.GetSurfaceAsset IndexOutOfRangeException` → 删除 `ImportedData` 旧目录与散落文件后重导；
  - 建筑旋转消失/黑影 → 检查是否错选 `Park` 模板或缺少 `m_OverrideLotSize` / 未绑定主建筑；
  - 墙面/地面旋转闪烁 → 跑 `audit_fbx_geometry.py` 定位共面重叠面或 `Z < 0.10m` 面片；
  - 拉远变色（如发蓝/发白） → 校准主材质 `_BaseColor`/`_MaskMap` 与 LOD0 `_Gls` 一致；
  - 菜单残留旧测试白模 → 核验零引用后备份并移出 `ImportedData`。

### Stage 7：自包含 `.cok` 统一打包、审计与发版
1. 在编辑器工作空间加载已保存的**主资产**（**严禁重新导入**）→ 打开构筑数据包面板 → 在 **`ADD ASSETS`** 中逐一添加全部顶层升级 Prefab → 点击 **`构筑数据包`**（构筑完成后弹出的「上传资产」仅用于 Paradox Mods，本地自用可直接关闭 `×`）。
2. 对生成的 `.cok` 运行解压级完整性审计：
   ```powershell
   py "<skill-dir>\scripts\audit_cok_package.py" --cok "<path-to-file.cok>" --expect "<Asset1,Asset2,...>" --forbid "<RetiredMassing>"
   ```
3. 拷贝 `.cok` 与 `.cok.cid` 至 `07_Build_Releases/<version>/`，写入含精确字节大小与 SHA-256 的 `RELEASE_NOTES.md`，更新 `README.md` / `HANDOFF.md`，经用户确认后执行 Git 提交、打标与推送（注意使用 GitHub 匿名邮箱防 `GH007` 拦截）。
