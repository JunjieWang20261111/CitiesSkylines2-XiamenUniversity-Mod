# XMU Siming Campus — Phase 3 Tier 2 West Academic & Qunxian-Rear Cluster Specification (`XMUTier2WestAcademic`)

> **Asset Name (Pure ASCII CamelCase, Zero Underscores)**: `XMUTier2WestAcademic`  
> **Target Game / Pipeline**: Cities: Skylines II (`v1.7.0f1`) Static Object Cluster  
> **Attachment to `XMUCampusBase`**: `Position = (0, 0, 0)`, `Rotation = (0, 0, 0)` (Campus-Origin-Centered, `Z_min = 0.00m`)  
> **Source Blueprint**: `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`  
> **Coordinate Mapping**: Blueprint `(cs2_x, cs2_z)` -> Blender `(x = cs2_x, y = -cs2_z, z = height)`

---

## 1. Scope & Building Roster (6 Tier 2 Base Buildings)

| # | Blueprint ID | Name | Blueprint Center `(cs2_x, cs2_z)` | Plan Size & Verts | Height | Photo-Calibrated Architectural Identity |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| 1 | `b-156412903` | **卢嘉锡楼** | `(-357.7, -74.7)` | `55.3 × 42.5m` (6-pt L-plan) | `24.55m` | 6-story cream-white structural grid + terracotta red-brick spandrel chemistry research tower, recessed crimson semicircular arch entrance portal with crisp bronze-gold **`盧嘉錫樓`** plaque, orange-red hipped roof + stepped flat terrace. |
| 2 | `b-560033656` | **亦玄馆** | `(-254.7, -168.9)` | `61.6 × 30.7m` (10-pt stepped) | `17.20m` | 4-story cream-brick facade flanked by warm red-brick end wings, signature 5-wide-segmental-arch pale granite south entrance portico with crimson spandrels & white diamond medallions, crisp gold **`亦玄館`** lettering, orange-red Jiageng pitched roof. |
| 3 | `b-156122777` | **群贤二** | `(-196.8, +5.4)` | `64.7 × 21.3m` (12-pt H-plan) | `11.80m` | 2-story pale Fujian granite ashlar colonnade hall behind Qunxian Hall, recessed crimson framed windows, orange-red Jiageng curved hipped roof with blue-white ridge trim. |
| 4 | `b-156122782` | **同安二** | `(-263.8, -10.6)` | `52.2 × 13.4m` (4-pt bar) | `11.50m` | 2-story pale Fujian granite square-pier open veranda colonnade with crisp white geometric patterned balustrades, orange-red Jiageng curved tiled roof & blue-white ornamental ridge. |
| 5 | `b-156122801` | **集美二** | `(-127.8, +28.5)` | `51.7 × 13.3m` (4-pt bar) | `11.50m` | Symmetrical 2-story pale Fujian granite open veranda colonnade with white balustrades & orange-red Jiageng curved roof matching 同安二. |
| 6 | `b-156165999` | **基金楼** | `(-231.9, -35.8)` | `35.3 × 14.4m` (8-pt stepped) | `15.50m` | 4-story cream & horizontal ice-blue ceramic tiled modern research building featuring curved corner balconies, vertical blue-glass stairwell tower, flat roof, and crisp **`基金樓`** signage. |

---

## 2. Verified Engineering & CS2 Validation Metrics

- **World Bounds (Campus-Origin `(0,0,0)`)**: `X ∈ [-388.4, -100.3] m`, `Y ∈ [-42.5, +187.9] m`, `Z ∈ [0.00, 24.55] m` (strictly inside `104×92` lot `[-416..+416, -368..+368]`, `0` collisions with Economics, Chemistry, Chemistry Lecture Hall, and Qunxian 5-hall ensemble).
- **Mesh Budgets**:
  - `XMUTier2WestAcademic.fbx` (LOD0): **`25,049` verts / `9,819` faces**, `1` material (`XMUTier2WestAcademic`), `0` N-gons, `0` degenerate faces.
  - `XMUTier2WestAcademic_Win.fbx`: **`2,288` verts / `572` quads**, **`0` materials** (native CS2 night-only parallax glazing across all 6 buildings + Jijin stairwell).
  - `XMUTier2WestAcademic_LOD1.fbx`: **`8,543` verts / `3,521` faces (`35.9%`)**, `1` material.
  - `XMUTier2WestAcademic_LOD2.fbx`: **`462` verts / `329` faces (`3.4%`)**, `1` material.
- **2048×2048 5-Map PBR Atlas & Validator**:
  - `XMUTier2WestAcademic_Emissive.png`: **`emis_max == 0`** (100% pure black — zero daytime glow under CS2 `v1.7.0f1` `DecorativeLight` default).
  - `settings.json`: `10` `sharedAssets` entries mapping `_LOD1_*` and `_LOD2_*` to main 2K PNGs.
  - `py 06_Scripts/pack_cs2_textures.py --validate --name XMUTier2WestAcademic --dir 04_ProjectFiles/XMUTier2WestAcademic`: **PASSED (`0 error(s)`)**.
- **Cycles Backface-Culled QA Previews** (`02_Blender_Models/P3_Tier2_WestAcademic/previews/`):
  - `p3t2w_01_cluster_aerial.png`, `p3t2w_02_lujiaxi_yixuan_hero.png`, `p3t2w_03_qunxian_rear_jijin_hero.png`, `p3t2w_04_lods_comparison.png` — all 4 visually inspected with zero inverted normals and razor-sharp `盧嘉錫樓`, `亦玄館`, and `基金樓` plaques.
