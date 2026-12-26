# CS2 Prefab (OdinSerializer)、二进制 `.loc`、UI 图标与原生植被技术参考

## 一、OdinSerializer `.Prefab` JSON 书写规范

CS2 `ImportedData\<AccountHash>\<AssetName>\*.Prefab` 使用 `Colossal.OdinSerializer` JSON 格式。外部脚本改写 `.Prefab` 时必须严格遵守以下语法规则，否则游戏加载时反序列化失败：

1. **引用格式**：外部资产引用必须写作 `$fstrref:"CID:<32位小写hex>"` 或 `$fstrref:"UnityGUID:<32位小写hex>"`（注意 `$fstrref:` 键本身**不加引号**！标准 JSON 解析器不认，需用自定义序列化器如 `OdinWriter` 输出）。
2. **`$id` 与 `$type` 编号连续且唯一**：
   - 每个引用类型对象（Class / List / Array）必须有唯一递增整数 `"$id": 0, 1, 2, ...`；
   - 每个完整类型名首次出现写作 `"0|Game.Prefabs.BuildingPrefab, Game"`，同文件内后续再次出现必须简写为整数索引 `0`；
   - 值类型结构体（Struct，如 `Unity.Mathematics.float3`、`int2`、`quaternion`）**不带 `"$id"`**，仅带 `"$type"`。
3. **修改前必须先备份到 `ImportedData` 之外**：切勿在 `ImportedData` 文件夹内留 `.bak` 或副本 `.Prefab`，CS2 会递归扫描 `ImportedData` 导致 CID 冲突！

### 常用关键组件片段

#### 1. 唯一建造机制（全城限建 1 座）
添加到主 `BuildingPrefab` 的 `components` 列表（零额外字段）：
```json
{
    "$id": 12,
    "$type": "15|Game.Prefabs.UniqueObject, Game",
    "name": "UniqueObject",
    "active": true
}
```

#### 2. 固定位扩展升级核心字段（`BuildingExtensionPrefab`）
- 根类型：`Game.Prefabs.BuildingExtensionPrefab, Game`
- `"m_Position": { "$type": ..., "x": 0, "y": 0, "z": 0 }`
- `"m_OverrideLotSize": { "$type": ..., "x": 104, "y": 92 }`（与主建筑地块完全一致，防裁剪！）
- `ServiceUpgrade` 组件：`"m_Buildings"` 包含主建筑 `$fstrref:"CID:<MainBuildingCID>"`，`"m_ForbidMultiple": true`，`"m_MaxPlacementOffset": -1`，`"m_MaxPlacementDistance": 0`；
- **必须删除**原模板中的 `BuildingTerraformOverride`。

#### 3. 自由摆放子建筑升级（`Sub-Building`）
- 根类型：`Game.Prefabs.BuildingPrefab, Game`
- `"m_LotWidth": 20, "m_LotDepth": 14`（按自身占地设置）
- `ServiceUpgrade` 组件：`"m_Buildings"` 指向主建筑 CID，`"m_ForbidMultiple": true`，`"m_MaxPlacementOffset": -1`，`"m_MaxPlacementDistance": 1500`（米）。

#### 4. `ObjectSubObjects` 挂载子建筑与原生树木
每项为 `Game.Prefabs.ObjectSubObjectInfo, Game`：
- 静态子建筑/伴生体：`m_Object = $fstrref:"CID:<SubCID>"`，`m_Position = (Unity X, Unity Y, Unity Z)`，`m_Rotation = quat_y(rot_y_deg)`，`m_ParentMesh = -1`（跟随地形）或 `0`（绑定主网格），`m_Probability = 100`。
- **原生 CS2 树木（如棕榈树/乔木）**：
  - `m_Object = $fstrref:"UnityGUID:<32位hex>"`
  - `m_Position = (Unity X, Unity Y, Unity Z)`（平地贴合地形取 `Y = 0`，抬高花坛/假山/半岛取对应高程米数）
  - `m_Rotation = quat_y(random_angle_deg)`
  - `m_ParentMesh = -1`（若需随地形贴合）或 `0`（若需按绝对高度立于自定义网格半岛/台地上）
  - `m_Probability = 100`
  - 若需锁定成年树形（避免刚种下全是小树苗），可在子物件中设置 `"m_Age": 0.55`、`m_PreserveAge`（若 `ObjectSubObjectInfo` 字段支持）或使用游戏默认树龄分布。

---

## 二、CS2 二进制 `.loc` (Version 1) 本地化格式

每个需要显示在建造菜单或升级面板的 Prefab，在同目录下存放：
- `<PrefabStem>_en-US.loc` + `<PrefabStem>_en-US.loc.cid`
- `<PrefabStem>_zh-HANS.loc` + `<PrefabStem>_zh-HANS.loc.cid`

二进制结构（小端序，详见 `scripts/write_cs2_loc.py`）：
1. `uint16 version = 1`
2. 3 个 7-bit 变长长度前缀 UTF-8 字符串：
   - 英文：`("en-US", "en-US", "English")`
   - 简中：`("zh-HANS", "zh-HANS", "简体中文")`
3. `uint32 entry_count`
4. `entry_count` 组 `(key_str, value_str)`：
   - 主建筑：`Assets.NAME[<AssetName>]`、`Assets.DESCRIPTION[<AssetName>]`
   - 升级包（**4 个键必须写全**）：
     - `Assets.NAME[<AssetName>]`
     - `Assets.DESCRIPTION[<AssetName>]`
     - `Assets.UPGRADE_NAME[<AssetName>]`
     - `Assets.UPGRADE_DESCRIPTION[<AssetName>]`
5. 尾部 `uint32 index_count = 0`。

`.cid` 文件内容为无碰撞的 32 位小写十六进制 MD5/SHA256 截断字符串（如对文件路径与内容计算并确认在全 `ImportedData` 唯一）。

---

## 三、定制菜单与升级 UI 图标装配规范

1. 用矢量工具（如 Python 生成 SVG + Inkscape 渲染）制作统一风格的扁平建筑剪影图标，导出 **`128×128`**（游戏 UI 推荐）与 **`256×256`**（高清归档）RGBA 透明底 PNG。
2. 安装到 CS2 全局贴图缓存目录：
   `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\ImportedData\TextureAssets\`
   文件名格式：`<AssetName>_Icon_128_<hash>.png` + 同名 `.png.cid`（内容为独立 32 位小写 hex CID）。
3. 在对应 `.Prefab` 的 `Game.Prefabs.UIObject` 组件中写入：
   `"m_Icon": "assetdb://global/<32位图标CID>"`
4. 构筑 `.cok` 时，CS2 会自动读取 `m_Icon` 并把对应的 PNG 图标打包进 `.cok` 内部，无需玩家额外安装任何文件。

---

## 四、已验证的 CS2 本体原生棕榈树 / 常用系统 `UnityGUID` 速查

以下 GUID 均经 `scripts/extract_native_guids.py` 直接从 CS2 `Cities2_Data\resources.assets`（Unity v22 `PrefabsMap`）提取并实机验证（如需查找橡树、松树、路灯、隐形人行道等其他原版资产，直接运行该脚本搜索即可）：

| 原版资产名 | 中文用途 | 精确 `UnityGUID` |
| :--- | :--- | :--- |
| `RoyalPalmTree01` | 大王椰子（高大行道树） | `UnityGUID:8bef03457a09d8744ad147d1afa6ab41` |
| `CoconutPalmTree01` | 椰子树（滨海/湖岸） | `UnityGUID:d823cd57035217a4089e2dd4fcc6d10d` |
| `SylvesterPalmTree01` | 银海枣（广场/庭院） | `UnityGUID:e5d523fcc99fa5747a2845db5e2b40cd` |
| `FloridaPalmTree01` | 佛罗里达棕榈（坡地/园林） | `UnityGUID:7fa0015ee800bf04199ceb004d0888d0` |
| `Pedestrian Spawn Location` | 行人/师生入口生成点 | `UnityGUID:c30226ded1fc8d64abee5d0bd2554bc4` |
| `Invisible Pedestrian Path` | 园区内部隐形步行连线 | `UnityGUID:934ebd9cc66c40041bc631f0c53821d0` |
| `Education & Research`（Service） | 教育与研究服务分类 | `UnityGUID:99af7a6b8f5eedd46a9a5f500f46ba28` |
| `Education`（UIGroup） | 教育建造菜单分组 | `UnityGUID:d159f5cf78b6ca1478d2b97603d0736b` |
| `University`（Unlock） | 大学解锁节点 | `UnityGUID:12b633b45350bcc408aa44f94b660a96` |
