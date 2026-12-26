# Phase 6B — Upgrade 5: Jiannan Auditorium 4-Hall Complex Specification (`XMUJiannanComplex` + `XMUJiannanWings`)

## 1. Overview & CS2 Integration Contract
- **Scope**: Upgrade 5 (`U5_Jiannan` pack in `CS2_Campus_Blueprint_v4.json`) — all four historic Jiageng crescent landmark buildings overlooking Shangxian Field (`上弦场`, Blender `(50.3, -314.2)`), constructed as two world-origin `(0, 0, 0)` fixed-slot CS2 v1.7.0f1 Static Object assets that drop directly onto `XMUCampusBase` with **0.00m alignment error** and **0 overlaps** against all 189 other blueprint items and `XMUCampusBase.fbx` roads/walkways.
- **Delivered CS2 Assets** (pure ASCII PascalCase, zero underscores `_`):
  1. `04_ProjectFiles/XMUJiannanComplex/` — **建南大会堂 (`b-560033573`)**
  2. `04_ProjectFiles/XMUJiannanWings/` — **成义楼 (`b-560033570`) + 南安楼 (`b-560033572`) + 南光楼 (`b-560033574`)**
- **Generator Scripts**:
  - `06_Scripts/generate_p6_u5_jiannan_textures.py` (2× 2048×2048 5-map PBR sets, backed up under `03_Texture_Sources/P6_U5_Jiannan/`)
  - `06_Scripts/build_p6_u5_jiannan.py` (Master `.blend`, 8 exported FBX meshes, 2 `settings.json`, built-in audits & 5 Backface-Culled Cycles QA renders)
- **Master Scene & QA Previews**:
  - `02_Blender_Models/P6_U5_Jiannan/P6_U5_Jiannan_Master.blend`
  - `02_Blender_Models/P6_U5_Jiannan/previews/p6_u5_01..05_*.png`

---

## 2. Real-Photo Architectural Fidelity Mapping
Verified directly from 18 reference photographs under `01_Reference_Design/P6_U3U5_Photos/05_JiannanAuditorium/`, `06_Chengyi_Nanan_Nanguang/`, and `04_ShangxianField/08_卫星_弧形场地与建南楼群.png`:

### 2.1 `XMUJiannanComplex` — 建南大会堂 (`b-560033573`)
- **3-Tier Cascading Emerald-Green Minnan Roofs (Front Pavilion)**:
  - Calibrated directly against `01_正面_校方全立面.jpg`, `02_正面_大台阶与入口.webp`, `05_航拍_背向海面的屋脊层次.webp`, and `07_细节_门楼重檐与山花.jpg`, harmonized with M1 `XMUQunxianHall`.
  - Glazed emerald-green cylindrical barrel tiles interleaved with warm terracotta-red pan valleys, ochre drip-tile eave borders, sculpted 3-segment sweeping cobalt-white-gold swallowtail ridges (`燕尾脊`), warm Minnan red-brick triangular E/W gables (`山墙`) with polychrome `山花` apex ornaments, crimson eave rafters, and 14 hanging polychrome golden-vermilion palace lanterns (`垂灯`, `08_细节_垂灯与彩绘构件.jpg`).
  - Top Grand Crown roof rests directly atop the 3F cobalt-blue loggia entablature (eliminating any artificial intermediate drum, matching `01` & `02` 1:1).
- **Classical Portico & Ceremonial Loggia**:
  - 6 grounded granite entrance steps (`Z = 0.22..1.32m`, strictly inside OSM footprint, `Z=0` skirts), flanking emerald-glazed bottle-baluster terraces (`绿釉花瓶栏杆`), 4 monumental tapered fluted classical stone columns on tall square pedestals (`09_细节_罗马柱与外门厅.jpg`), full-width dentil entablature, recessed vestibule with dark indigo arched double entrance doors & 5 circular stone rosette windows (`_Win`).
  - 2F seven-bay pale Fujian dressed granite facade with crimson wooden louvered shutters (`_Win` transoms).
  - 3F recessed 3-bay ceremonial loggia with slotted white stone balusters, razor-sharp traditional right-to-left carved granite plaque **`堂 會 大 南 建`** (`06_细节_建南大会堂匾额与廊窗.webp`), 2 slender round granite columns, cobalt-blue coffered ceiling, and white multi-pane French gallery mullions proud of 3 `_Win` glass bays.
- **Rear Basilica Auditorium Nave & North Stage House**:
  - Calibrated from `03_斜视`, `05_航拍`, `10_细节_屋面嘉庚瓦.jpg`, `12_背面_西北角`: 7-bay side-aisle granite walls with buttress piers & crimson shutters, lower pitched warm terracotta-orange aisle roofs, continuous white-framed clerestory window band (`_Win`), monumental pitched terracotta-orange upper nave roof extending seamlessly into the North transverse stage house roof, upper ridge ventilation monitor clerestory, and North backstage projection matching all 21 OSM vertices.

### 2.2 `XMUJiannanWings` — 成义楼 (`b-560033570`) + 南安楼 (`b-560033572`) + 南光楼 (`b-560033574`)
- **Exact 5-Zone 16-Vertex Decomposition**: Each hall is parsed directly from its 16 OSM vertices (`Left Pavilion`, `Left Bar`, `Center Entrance Pavilion`, `Right Bar`, `Right Pavilion`) in its right-handed local frame facing Shangxian Field.
- **Authentic Jiageng Masonry & Interlocked Brick-Granite Quoins**:
  - Pale warm Fujian dressed granite block walls (`南光楼_06`, `南安楼_03`, `成义楼_02`) paired with **36 raised serrated Minnan red-brick & grey-granite interlocked corner quoins (`红砖白石齿状转角`)** (`南光楼与成义楼_07_楼额与转角砌筑.jpg`) mapped across full `[0..1]` horizontal UV width on every projecting pavilion corner.
- **True 3D Entrance Arcades, Curved Arched 3F Windows & Building-Specific Gables**:
  - 3-arch semicircular ground-floor classical entrance colonnades with molded archivolts, projecting keystones, shaded vestibules, and dark double doors (`南光楼_06`).
  - Curved semicircular 4-quad `_Win` fanlight arches (`win_arch()`) on 3F arched crimson shutters preserving smooth arch geometry.
  - Per-hall authentic customization & crisp right-to-left carved stone plaques:
    - **成义楼 (`b-560033570`)**: Stepped-shoulder triangular gables, 2 wide arched 3F center bays, triangular 2F window pediments, 4 arched 3F wing pavilion bays, plaque **`義 成`**.
    - **南安楼 (`b-560033572`)**: S-curved Baroque-Jiageng gables, 3 arched 3F center bays, 3 rectangular wing bays + circular gable oculi, 6-bay connector bars, plaque **`安 南`**.
    - **南光楼 (`b-560033574`)**: S-curved Baroque-Jiageng gables, 3 arched 3F center bays, 3 rectangular wing bays + circular gable oculi, 6-bay connector bars, plaque **`光 南`**.
  - Warm terracotta-red intersecting three-ridge pitched roofs with stone ridge caps and modest `0.42m` eave overhang preserving >1.1m clearance to neighboring `Base` buildings (`b-560033571` at 1.56m, `b-152570691` at 2.15m).

---

## 3. Blueprint Coordinates & Front-Facing Orientation Verification
Target center of Shangxian Field (`w1485932617`) in Blender coordinates: `(50.30, -314.20)`.

| Blueprint ID | Hall Name | Blender Center `(X, Y)` | Footprint `L × W` | Derived Front Normal `(-ly)` | `dot(Front, to_Shangxian)` | Nearest Road/Bldg Clearance |
|---|---|---|---|---|---|---|
| `b-560033573` | 建南大会堂 | `(+50.70, -222.30)` | `67.6m × 51.8m` (21v) | `(-0.0193, -0.9998)` (South) | **`+0.9999`** | `1.21m` (`XMUCampusBase`), `18.02m` (上弦场) |
| `b-560033570` | 成义楼 | `(-124.00, -309.10)` | `70.4m × 31.6m` (16v) | `(+0.6889, -0.7249)` (ESE) | **`+0.7098`** | `1.56m` (`b-560033571`), `12.13m` (`XMUCampusBase`) |
| `b-560033572` | 南安楼 | `(-41.60, -249.60)` | `71.2m × 28.4m` (16v) | `(+0.3964, -0.9181)` (SSE) | **`+0.8522`** | `4.41m` (`XMUCampusBase`), `20.63m` (上弦场) |
| `b-560033574` | 南光楼 | `(+143.00, -239.10)` | `71.0m × 29.9m` (16v) | `(-0.1139, -0.9935)` (SSW) | **`+0.7139`** | `2.15m` (`b-152570691`), `3.34m` (`XMUCampusBase`) |

- Pairwise footprint overlaps against all 189 other blueprint items: **`0`**.
- `XMUCampusBase.fbx` vertices inside any of the 4 U5 footprints: **`0`**.

---

## 4. Exact Exported Asset Metrics & CS2 v1.7.0f1 Audit

| Metric | `XMUJiannanComplex` | `XMUJiannanWings` | CS2 v1.7.0f1 Limit / Law | Status |
|---|---:|---:|---|---|
| **LOD0 Verts / Faces** | `18,660v / 4,768f` | `38,858v / 9,715f` | `< 42,000v` (Unity `< 65,535`) | PASS |
| **LOD0 Material** | `1` (`XMUJiannanComplex`) | `1` (`XMUJiannanWings`) | Exactly `1`, matching `<AssetName>` | PASS |
| **`_Win` Verts / Faces** | `488v / 122f` | `1,960v / 490f` | Native parallax night windows | PASS |
| **`_Win` Materials** | **`0`** | **`0`** | Strictly `0` materials | PASS |
| **LOD1 Verts / Faces (%)** | `4,804v / 1,217f` (**25.5%**) | `7,868v / 1,967f` (**20.2%**) | `< 48%` of LOD0 faces; 1 mat | PASS |
| **LOD2 Verts / Faces (%)** | `1,942v / 498f` (**10.4%**) | `3,012v / 753f` (**7.8%**) | `< 600f` / `< 1,500f`; 1 mat | PASS |
| **World Bounds X (m)** | `[+23.92, +76.25]` | `[-159.65, +180.90]` | Inside `[-416.0, +416.0]` | PASS |
| **World Bounds Y (m)** | `[-254.07, -185.52]` | `[-343.79, -219.50]` | Inside `[-368.0, +368.0]` | PASS |
| **World Bounds Z (m)** | `[0.00, 26.49]` | `[0.00, 18.38]` | Seated at `Z = 0.00m` | PASS |
| **NaN / N-Gons / Degen** | `0 / 0 / 0` | `0 / 0 / 0` | Strictly `0` across LOD0/1/2/`_Win` | PASS |
| **`low_horiz (<0.10m)`** | **`0`** | **`0`** | Strictly `0` across LOD0/1/2 | PASS |
| **PBR Texture Size (×5)** | `2048×2048` uniform | `2048×2048` uniform | 5 PNGs + 10 `sharedAssets` | PASS |
| **`_Emissive.png` max** | **`0`** (pure black) | **`0`** (pure black) | Strictly `0` | PASS |
| **`_MaskMap.png` B max** | **`0`** | **`0`** | Strictly `0` | PASS |
| **`_ControlMask.png` RGB max** | **`0`** | **`0`** | Strictly `0`, A=SnowRemove | PASS |
| **`pack_cs2_textures.py --validate`** | **`0 error(s)`** | **`0 error(s)`** | Zero errors | PASS |

---

## 5. Backface-Culled Cycles Visual QA Summary
All 5 previews under `02_Blender_Models/P6_U5_Jiannan/previews/` were rendered with single-sided Backface Culling (`ShaderNodeNewGeometry.Backfacing -> Transparent BSDF`) and inspected visually:
1. `p6_u5_01_jiannan_4hall_crescent_aerial.png` — Wide aerial looking North across Shangxian Field framing all 4 halls cleanly in crescent arc inside `XMUCampusBase`.
2. `p6_u5_02_jiannan_auditorium_front_closeup.png` — Front hero closeup verifying 3-tier emerald-red roofs directly atop 3F cobalt loggia, sculpted curved swallowtail tips, slotted stone balusters, unmirrored **`堂 會 大 南 建`** plaque, 3D white French mullions over `_Win` glass, 4 fluted columns, dentil cornice, 6 steps, rosettes, and hanging palace lanterns.
3. `p6_u5_03_jiannan_rear_roof_tiers.png` — Rear/side oblique verifying watertight terracotta nave-to-stage-house junction, continuous basilica clerestory (`_Win`), ridge ventilation monitor, warm red-brick front gables, and emerald side terrace balustrades.
4. `p6_u5_04_chengyi_nanan_nanguang_closeups.png` — 3-panel sunlit closeups verifying unmirrored **`義 成`**, **`安 南`**, and **`光 南`** plaques, serrated interlocked red-brick & grey-granite corner quoins, smooth curved arched 3F fanlight windows, and true 3D keystoned entrance arcades.
5. `p6_u5_05_topdown_campus_overlay.png` — Orthographic top-down overlay with `XMUCampusBase.fbx` and neighboring `Base` footprints proving 0 road/walkway/building overlap.

---

## 6. Bilingual Localization JSON Snippets (Ready for Master Merge)

### `en-US` (`05_UI_Localization/Localization_en-US.json`)
```json
{
  "Assets.NAME[XMUJiannanComplex]": "Xiamen University - Jiannan Auditorium",
  "Assets.DESCRIPTION[XMUJiannanComplex]": "Completed in 1954 as the crowning centerpiece of Xiamen University's iconic coastal crescent overlooking Shangxian Field, Jiannan Auditorium exemplifies grand Jiageng architecture with three-tier cascading emerald-green glazed barrel-tile and terracotta roofs, sweeping Minnan swallowtail ridges, hanging polychrome palace lanterns, a four-column classical stone portico, a cobalt-coffered third-floor ceremonial loggia bearing the carved 'Jiannan Auditorium' tablet, and a basilica terracotta-roofed grand performance hall. Baked at campus origin (0, 0, 0) for XMUCampusBase.",
  "Assets.NAME[XMUJiannanWings]": "Xiamen University - Jiannan Crescent Wings (Chengyi, Nanan & Nanguang Halls)",
  "Assets.DESCRIPTION[XMUJiannanWings]": "Three monumental Jiageng academic halls—Chengyi Hall, Nanan Hall, and Nanguang Hall—curving gracefully around Shangxian Field on either side of Jiannan Auditorium. Distinguished by pale Fujian dressed granite masonry, iconic serrated red-brick and granite corner quoins, three-arch ground-floor keystoned entrance colonnades, crimson louvered shutters, warm terracotta-red intersecting three-ridge roofs, and Baroque-Minnan stepped-curved stone gables inscribed with their historic carved tablets. Baked at campus origin (0, 0, 0) for XMUCampusBase."
}
```

### `zh-HANS` (`05_UI_Localization/Localization_zh-HANS.json`)
```json
{
  "Assets.NAME[XMUJiannanComplex]": "厦门大学 · 建南大会堂",
  "Assets.DESCRIPTION[XMUJiannanComplex]": "建于1954年、面向大海与上弦场的厦门大学建南楼群核心地标。整座大礼堂尽显嘉庚建筑巅峰气韵：正面三层跌落式翠绿琉璃筒瓦配闽南红板瓦重檐歇山屋顶、彩绘双翘燕尾脊、檐下红金宫灯垂花，搭配四根经典罗马柱廊门厅、三层蓝色藻井仪式廊窗及“建南大会堂”石刻匾额；后部衔接巴西利卡式双层闽南红瓦高窗礼堂主厅与北侧舞台楼。以校园世界原点 (0, 0, 0) 精准贴合 XMUCampusBase。",
  "Assets.NAME[XMUJiannanWings]": "厦门大学 · 建南弧形配楼群（成义楼·南安楼·南光楼）",
  "Assets.DESCRIPTION[XMUJiannanWings]": "环抱上弦场、呈宏大弧形分列建南大会堂东西两侧的三座嘉庚风格经典教学楼——成义楼、南安楼与南光楼。建筑采用闽南浅色花岗岩条石砌筑，配标志性红砖白石齿状交错转角隅石、底层三拱券拱心石入口柱廊、朱红百叶长窗及圆拱顶窗、暖橘红三脊交叉坡屋顶，以及分别镌刻“成义”“南安”“南光”石额的弧形阶梯山花山墙。以校园世界原点 (0, 0, 0) 精准贴合 XMUCampusBase。"
}
```
