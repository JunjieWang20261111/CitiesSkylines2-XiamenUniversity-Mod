# CS2 (`v1.7.0f1+`) 引擎底层 14 条实测排雷铁律

> 本清单每一条均来自《城市：天际线 2》`v1.7.0f1` 实机报错、`.Surface` 二进制抓包与 `Game.dll` IL 反编译验证，**切忌凭 Blender/Unity 经验猜测绕过**。

---

## 铁律 1：资产名严禁包含下划线 `_`，且路径必须纯 ASCII
- **症状**：导入后模型全黑、丢贴图或控制台报 `Suffix _xxx does not resolve`。
- **根因**：CS2 AssetPipeline 将文件名中的 `_` 保留为贴图/子网格后缀分隔符（如 `_BaseColor`、`_LOD1`、`_Win`）。若资产名本身含 `_`（如 `XMU_Hall`），导入器会错误截断前缀。
- **规范**：`04_ProjectFiles/<AssetName>/` 必须纯英文 PascalCase（如 `XMUQunxianHall`），且绝对路径不含任何中文字符。

## 铁律 2：FBX 导出参数锁死 `FBX_SCALE_NONE` 与坐标系映射
- **症状**：建筑缩成 1/100 蚂蚁大小、放大 100 倍或左右镜像翻转。
- **唯一正确导出代码**：
  ```python
  bpy.ops.export_scene.fbx(
      filepath=str(filepath), use_selection=True, object_types={"MESH"},
      global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
      axis_forward="-Z", axis_up="Y", bake_space_transform=True,
      use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
      add_leaf_bones=False, bake_anim=False, path_mode="AUTO",
  )
  ```
- **Blender → CS2 Unity 左手系精确转换**：
  - 位置：`(Unity X, Unity Y, Unity Z) = (-Blender X, +Blender Z, -Blender Y)`
  - 水平旋转：`Unity Euler Y = -Blender RotZ`
  - 建筑正面（接路侧）：Blender 朝 **`-Y`**，对应 CS2 **`+Z`（Front）**。

## 铁律 3：单 FBX 顶点数红线 `< 38,000`（Blender）
- **根因**：CS2 单个几何资产顶点上限为 `65,535`（16-bit 索引缓冲）。Unity 导入时因硬边法线与 UV 缝合会裂点至 Blender 顶点数的 `1.3–1.8×`。
- **规范**：单 FBX Blender 顶点控制在 `< 38,000`（裂点后 `< 50,000`）。超限大建筑群拆分为「1 个主资产 + 1–2 个同原点 `(0,0,0)` 无下划线静态伴生体」，通过 `ObjectSubObjects` 在 `(0,0,0)` 无缝合装。

## 铁律 4：材质槽严格分离（主网格 1 材质，`_Win`/`_Gls` 0 材质）
- 主网格、`_LOD1`、`_LOD2`：必须且仅限 **1 个** 材质，名称与基础资产名完全相同。
- `_Win.fbx`（视差发光窗）、`_Gls.fbx`（透明反射玻璃）：`len(obj.data.materials) == 0`。挂载任何材质都会导致引擎无法绑定原生玻璃/视差着色器。

## 铁律 5：⚠️ `v1.7.0f1` 严禁使用 `_Wtr.fbx`！改用主网格高光泽 PBR 水面
- **实机证据**：抓包 `ImportedData` 中由 `_Wtr.fbx` 生成的 `.Surface` 发现，`v1.7.0f1` 官方导入器**并无独立水体着色器**，会将 `_Wtr` 回退成普通不透明 `Default` 材质并强行贴上父资产 `_BaseColor.png`（导致湖面变草绿、放生池贴满建筑牌匾字）。
- **正解**：彻底删除所有 `*_Wtr.fbx`。在主网格（LOD0/1/2 同步）直接建模水面，在 `_BaseColor` 划出专用深碧绿/蔚蓝水体 UV 区域，配合：
  - `_MaskMap`：`R(Metallic) = 14–20`、`G(Coat) = 245–248`、`B = 0`、`A(Glossiness) = 246–248`；
  - `_ControlMask`：`A(SnowRemove) = 255`（冬季水面不积雪）；
  - `_Normal`：多尺度正弦波纹高度场生成的 OpenGL `+Y` 法线；
  - `_Emissive`：`0`（纯黑）。

## 铁律 6：⚠️ 强制零自发光（`emis_max == 0`），消灭白日过曝
- **根因**：只要 `_Emissive.png` 含任何非零像素，CS2 导入器默认附加 `EmissiveProperties` 的 `SingleLightMapping (purpose = 34 DecorativeLight, intensity = 5.0)`，造成**白天 24 小时常亮 500% HDR 白块**，牌匾文字完全糊成一团白光。
- **正解**：
  - 全部生产资产 `_Emissive.png` 必须 **100% 纯黑 `(0, 0, 0)`**（自动化断言 `emis_max == 0`）；
  - 全部窗户、玻璃门厅、商业橱窗、塔楼办公灯交由零材质 `_Win.fbx`（外偏墙体 `5–6cm`）原生昼灭夜亮；
  - 牌匾与题字靠清晰的高对比度 `_BaseColor` + 轻微深色阴刻投影 + `MaskMap.R` 金属质感实现白天锐利易读。

## 铁律 7：反地形 Z-Fighting 铁律（`low_horiz(< 0.10m) == 0`）
- **根因**：CS2 地表网格在大地块上存在几厘米高程插值与深度缓冲精度抖动，任何铺在 `Z = 0.00–0.08m` 的大面积水平面（假草坪、铺装、跑道、水底）在缩放/旋转视角时必然剧烈闪屏。
- **正解**：
  - **绝对不建假草坪面片**：开放绿地留空，由 CS2 原生地表呈现（同时天然支持四季变色与冬季积雪）；
  - 所有硬质面（道路、广场、跑道、庭院、池底）抬升至 **`Z ≥ 0.120m`**（不同铺装层间高差 **`≥ 2.5cm`**，如跑道 `0.145m` < 绿茵 `0.175m` < 广场 `0.220m`），四周必须加垂直落地侧裙直抵 `Z = 0.000m`；
  - 严禁悬空朝下大平面（`down_horiz == 0`）。

## 铁律 8：反建筑墙面共面 Z-Fighting（2D SAT 自动检测）
- **真实案例**：多层组合建模时（如砖墙主核 + 退台幕墙 + 端部石材框架），如果两个 Box 的外表面落在同一精确坐标（间距 `0.0000m`），旋转镜头时两种材质会锯齿状剧烈闪白影。
- **规范**：相邻/嵌套构件必须错开至少 `5cm`（或让内层主核提前缩进外框架 `≥ 0.5–1.6m`），并在导出后强制运行 `scripts/audit_fbx_geometry.py` 确认 2D SAT 共面重叠对清零。

## 铁律 9：LOD0 `_Gls` 与 LOD1/LOD2 主贴图色温一致
- **实机证据**：反查官方 `Skyscrapers` 资产包 `Blob.cok` 证实，`_Gls` 与 `_Win` **永远只在 LOD0 生效**，LOD1 和 LOD2 仅渲染主材质。
- **真实案例**：若玻璃幕墙建筑在 LOD0 表面覆盖了深色反光的 `_Gls.fbx`，而底下的 `_BaseColor` 画成了高饱和亮天蓝 + 低金属度（`metal = 32`），近景看似深沉正常，拉远切入 LOD1/LOD2 失去 `_Gls` 遮罩后会瞬间暴露成亮天蓝色塑料柱。
- **正解**：全玻璃幕墙的主贴图 `_BaseColor` 必须与 `_Gls` 视觉观感对齐（如深钢蓝灰 `RGB(36–46, 50–62, 62–74)` + 高金属度 `105–130` + 高清漆 `160–175` + 高光泽 `230–236`），牌匾底板同步对齐同色系，确保 LOD0 → LOD1 → LOD2 过渡零色跳。

## 铁律 10：固定位扩展升级的模板与裁剪盒铁律（`Game.dll` IL 实证）
- **症状**：固定位扩展升级在旋转镜头或拉近时整栋消失或地面产生大片黑影。
- **根因（反编译 `Game.Prefabs.BuildingInitializeSystem.OnUpdate` `IL_06CF–09BE`）**：
  - 引擎强制用 `m_OverrideLotSize × 8m`（若为 `(0,0)` 则取 `ServiceUpgrade.m_Buildings[0]` 地块尺寸）覆写 `BuildingExtensionPrefab` 的视锥与阴影包围盒 `ObjectGeometryData.m_Bounds.xz`；
  - 从原版小模板（如 `University01 Park` 或未改绑的 `University01 Extension Wing`）导入后，包围盒只有原版小地块（如 `18×18` 格），超出该盒子的远端校园建筑在旋转视角时即被错误视锥裁剪！
- **唯一正解**：
  1. 全部固定位自动长出升级导入时**必须选 `BuildingExtensionPrefab` 模板**（如 `University01 Extension Wing`），**严禁选 `Park` 或 `Library`**；
  2. 写入 `m_Position = (0,0,0)`、`m_OverrideLotSize = (主地块宽格, 主地块深格)`、`ServiceUpgrade.m_Buildings = [主建筑 CID]`、`m_ForbidMultiple = true`；
  3. **彻底移除**模板自带的 `BuildingTerraformOverride`（防止整平覆盖主建筑地形）。
- `University01 Park`（`BuildingPrefab`）仅用于**玩家自由拖拽摆放的校外 `Sub-Building`**（需设自身 `m_LotWidth / m_LotDepth`、`m_MaxPlacementOffset = -1`、`m_MaxPlacementDistance = 1500` 等）。

## 铁律 11：重新导入报错 `RenderPrefab.GetSurfaceAsset IndexOutOfRangeException` 的根因与解法
- **根因**：对同一资产反复覆写导入（尤其增删了 `_Win`/`_Gls`/`_Wtr` 导致子网格数量变化）时，CS2 `ImportedData` 目录残留旧的 `.Prefab` / `.Surface` 索引导致 `ManagedBatchSystem.CreateBatch` 越界崩溃。
- **解法**：关闭 CS2 → 删除 `ImportedData\<AccountHash>\<AssetName>\` 文件夹及同级所有 `<AssetName>_*.Geometry/.Surface/.Texture/.cid` 散落文件 → 重启编辑器干净重导。

## 铁律 12：唯一建造机制（`UniqueObject`）与防重复升级
- 标志性大学、地标塔、枢纽等全城只应建造 1 座的主建筑，在 `components` 中加入原生零字段组件 `Game.Prefabs.UniqueObject`（与原版独特大学一致）；
- 所有升级包在 `ServiceUpgrade` 中设置 `"m_ForbidMultiple": true`。

## 铁律 13：修改 `ImportedData` 必须先关闭游戏（切忌在编辑器中误点保存）
- CS2 启动后会将全部用户 `.Prefab` 载入内存；如果游戏开着时由外部脚本修改了磁盘 `.Prefab`，玩家在编辑器点保存会瞬间把旧内存写回磁盘覆盖新配置。标准口诀：**改盘前关游戏（或不保存直接重启），重开游戏即生效**。

## 铁律 14：打包含升级包的单一 `.cok` 必须使用 `ADD ASSETS`
- **根因**：依赖指针是 `Upgrade.ServiceUpgrade.m_Buildings -> MainBuilding`，主建筑并不反向引用升级包。仅打包主建筑只会打入基础建筑，不会包含任何升级！
- **解法**：在编辑器工作空间加载已保存的主建筑（**切忌重新导入**）→ 打开 `构筑数据包` → 在 **`ADD ASSETS`**（过滤器 `PrefabAsset, -RenderPrefab`）中逐个添加全部顶层升级 Prefab → 点击 `构筑数据包`（各升级的伴生体、定制图标 `.png` 与双语 `.loc` 会被自动递归打包）。构筑后弹出的 `上传资产` 面板仅用于 Paradox Mods 在线发布，本地自用直接点 `×` 关闭即可。
