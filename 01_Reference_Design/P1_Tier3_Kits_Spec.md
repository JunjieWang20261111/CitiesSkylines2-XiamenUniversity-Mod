# Phase 1 规格与交付记录 — 嘉庚共享材质库与 Tier 3 八大标准化母版库

> **状态**：✅ 全部 8 套母版均已通过 Blender 背面剔除 Cycles QA 审查、`pack_cs2_textures.py --validate`（0 errors）与双语本地化补齐  
> **覆盖蓝图目标**：`CS2_Campus_Blueprint_v4.json` 中全部 **`135` 栋** Tier 3 基础建筑（凌峰、大南、敬贤、凌云、勤业、芙蓉、南光、石井、白城 9 大片区）  
> **母版工程文件**：`02_Blender_Models/Base_Kits/XMUTier3Kits_Master.blend`  
> **共享主材质源**：`03_Texture_Sources/Base_Kits/XMUJiagengTrim_*.png`（`2048×2048` 5 贴图主源，以 2× Lanczos 超采样导出 `1024×1024` 进各资产目录，后续 Phase 3 Tier 2 22 栋半定制建筑可直接复用该 2K 主源！）

---

## 一、共享嘉庚材质图集（`XMUJiagengTrim` — 13 大核心建筑材质区）

由 `06_Scripts/generate_p1_jiageng_trimsheet.py` 全程序化生成并配套真实高度场计算的 OpenGL `+Y` 法线图：
- **墙体三件套**：`GRANITE_ASHLAR`（闽南暖白花岗岩条石砌墙）、`RED_BRICK_WALL`（芙蓉/石井/凌峰经典闽南红砖墙）、`CREAM_STUCCO`（米白粉刷上层立面）；
- **屋顶与脊饰**：`ROOF_RED_TILE`（嘉庚暖陶橙红筒瓦，带真实瓦垄起伏法线）、`RIDGE_SWALLOWTAIL`（白灰塑+暖红+钴蓝细边燕尾翘脊带）、`GABLE_CRIMSON`（朱红山花木构与檐口）、`ROOF_FLAT_TERRA`（平顶露台红陶方砖）；
- **建筑细部与夜景**：`GRANITE_PLINTH`（粗面花岗岩勒脚）、`GRANITE_TRIM`（光滑花岗岩柱廊/线脚/隅石）、`CRIMSON_SHUTTER`（深枣红百叶木窗/大门）、`BALUSTRADE`（花岗岩花瓶柱栏杆）、`BALCONY_RECESS`（自带 `_Emissive` 暖黄走廊夜灯的阴影外廊）、`DARK_METAL`（深青铜金属栏杆/百叶）。

---

## 二、8 套标准化 Tier 3 母版规格与实测网格指标

所有资产均遵循 **CS2 无下划线纯驼峰命名**、**`FBX_SCALE_NONE` 1:1 米制导出**、**`_Win` 零材质 3D 视差内景窗**、**`settings.json` LOD1/LOD2 贴图共享**：

| 序号 | 资产内部名（`04_ProjectFiles/`） | 中文定位 | 尺寸 `宽×深×高` (m) | 蓝图复用数 | 建筑风貌特征 | LOD0 面数 | `_Win` 窗数 | LOD1 / LOD2 面数 |
| :---: | :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| 1 | `XMUKitAcademicComplexL` | 厦大嘉庚综合教学楼（大型） | `56 × 30 × 21.9` | 1 | 5 层 U 形庭院、花岗岩+米白立面、双南翼+三歇山翘脊 | ~1,742 | 177 | 167 / 84 |
| 2 | `XMUKitAcademicHallM` | 厦大嘉庚教学办公楼（中型） | `44 × 26 × 19.6` | 4 | 4 层全花岗岩条石、挑高十字交叉中阁歇山顶、四柱门廊 | ~914 | 82 | 109 / 36 |
| 3 | `XMUKitCampusBlockM` | 厦大校园学院楼（中型） | `30 × 18 × 17.0` | 10 | 4 层花岗岩基座+米白壁柱立面、门廊与嘉庚红瓦歇山顶 | ~1,011 | 88 | 91 / 28 |
| 4 | `XMUKitDormBarL` | 厦大嘉庚长排学生公寓（大型） | `64 × 12 × 21.1` | 3 | 6 层经典长排宿舍、南向分间花岗岩阳台栏杆、北侧双楼梯间 | ~2,200 | 198 | 123 / 78 |
| 5 | `XMUKitDormBarM` | 厦大芙蓉风红砖宿舍楼（中型） | `42 × 12 × 18.2` | 17 | 5 层花岗岩底层+闽南红砖墙身、南向分间阳光阳台与翘脊红瓦 | ~1,260 | 110 | 103 / 73 |
| 6 | `XMUKitDormBarS` | 厦大山坡外廊宿舍楼（小型） | `26 × 10 × 15.1` | 32 | 4 层紧凑型勤业/石井片区宿舍、暖光外廊与花岗岩栏杆 | ~640 | 52 | 83 / 58 |
| 7 | `XMUKitPavilionS` | 厦大历史红砖教工楼（小型） | `18 × 11 × 12.7` | 7 | 3 层历史红砖+白花岗岩隅石小楼、柱廊大门与燕尾脊歇山顶 | ~466 | 36 | 76 / 23 |
| 8 | `XMUKitVillaXS` | 厦大闽南风情红砖小楼（迷你） | `13 × 8 × 9.8` | 61 | 2 层凌峰/石井红砖小别墅、门廊与双翘角红瓦坡顶 | ~256 | 16 | 76 / 23 |

---

## 三、QA 渲染核验与一键复现命令

- **全家福正面 QA（开启背面剔除）**：`02_Blender_Models/Base_Kits/previews/p1_01_all_8_kits_front.png`
- **背面立面 + LOD1/LOD2 对比 QA**：`02_Blender_Models/Base_Kits/previews/p1_02_all_8_kits_rear_lods.png`
- **一键从源码复现**：
  ```powershell
  py 06_Scripts/generate_p1_jiageng_trimsheet.py
  & "E:\Blender\blender.exe" --background --python 06_Scripts/build_p1_tier3_kits.py
  ```
