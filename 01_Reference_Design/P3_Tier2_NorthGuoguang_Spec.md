# XMU Siming Campus — Phase 3 Tier 2 North Guoguang & Science Cluster Specification (`XMUTier2NorthGuoguang`)

> **Asset Name (Pure ASCII CamelCase, Zero Underscores)**: `XMUTier2NorthGuoguang`  
> **Target Game / Pipeline**: Cities: Skylines II (`v1.7.0f1`) Static Object Cluster  
> **Attachment to `XMUCampusBase`**: `Position = (0, 0, 0)`, `Rotation = (0, 0, 0)` (Campus-Origin-Centered, `Z_min = 0.00m`)  
> **Source Blueprint**: `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`  
> **Coordinate Mapping**: Blueprint `(cs2_x, cs2_z)` -> Blender `(x = cs2_x, y = -cs2_z, z = height)`

---

## 1. Scope & Building Roster (6 Tier 2 Base Buildings)

| # | Blueprint ID | Name | Blueprint Center `(cs2_x, cs2_z)` | Blender Center `(x, y)` | Plan Size & Verts | Roof / Crest Height | Photo-Calibrated Architectural Identity |
|---|---|---|---|---|---|---|---|
| 1 | `b-459839527` | **国光一号楼** | `(+16.7, -229.2)` | `(+17.0, +228.9)` | `75.0 × 20.6m` (4-pt, `-14.6°`) | `13.8m` ridge (`14.4m` gables) | Historic 3-story Jiageng long academic/residential hall on granite plinth with pale Fujian granite piers, warm red-brick veranda spandrels, crimson shuttered window bays (`_Win`), central entrance hood, and continuous orange-red cylindrical terracotta pitched gable roof punctuated by **7 rhythmic projecting white-stone transverse stepped gables** (2 end + 5 interior firewalls) & south dormer/portico accents. |
| 2 | `b-459839526` | **国光二号楼** | `(+30.6, -286.1)` | `(+30.7, +285.9)` | `77.1 × 19.9m` (4-pt, `-13.6°`) | `13.6m` ridge (`14.2m` gables) | Parallel historic 3-story Jiageng long hall matching Guoguang 1's pale granite & warm red-brick colonnade rhythm, 3-story crimson-trimmed window bands (`_Win`), and continuous orange-red pitched terracotta roof divided into 6 structural bays by **7 projecting white-stone transverse stepped gables**. |
| 3 | `b-459839525` | **国光三号楼** | `(+39.4, -328.8)` | `(+39.4, +328.9)` | `73.0 × 18.7m` (7-pt, `-13.5°`) | `13.4m` ridge (`14.0m` gables) | Northmost historic 3-story Jiageng long hall strictly honoring its 7-pt blueprint footprint (including stepped rear projection), crowned by matching orange-red terracotta pitched roof with **7 white-stone transverse stepped gables** & full `_Win` glazing. |
| 4 | `b-560033661` | **克立楼** | `(+72.4, -193.5)` | `(+74.6, +194.4)` | `50.4 × 30.8m` (12-pt, `-13.0°`) | `14.0m` front podium / `19.2m` wing / `23.8m` tower | **Xiamen University Conference Center**: deeply horizontal-scored cream granite front podium cantilevered over a recessed SW pilotis entrance; iconic chamfered SW corner vertical granite fin (`16.0m`) bearing bold vertical **`克立樓`** lettering & sculpted **square-framed circular stone relief**; West wall horizontal **`廈門大學會議中心`** lettering & rhythmic square-circle relief datum band; projecting 2F South gridded blue-gray glass curtain bay (`_Win`); stepped mid-height conference wing (`19.2m`) with 6 deep vertical-fin loggia bays; soaring asymmetrical diagonal-crested white granite rear tower (`23.8m`) with recessed corner glass slot and rear orange-red pitched roof slope. |
| 5 | `b-560033662` | **建文楼** | `(+8.3, -205.8)` | `(+7.7, +203.9)` | `49.3 × 27.1m` (8-pt, `-13.5°`) | `17.6m` parapet / `19.8m` ridge / `21.4m` corner peaks | Dignified 5-story pale Fujian granite humanities hall featuring **twin symmetrical diagonal-crested corner towers** (East tower inscribed vertically **`建文樓`** in metallic gold), orange-red terracotta pitched roof with central monitor strip nestled between the twin towers, alternating ribbon & punched blue-tinted window bays across Floors 2–5 (`_Win`), **Minnan red-brick ground-floor arched arcade piers** (4 arched bays per wing), and its signature **grand central semicircular stone arch portico** (`15m × 6.4m × 9.6m`) adorned with red-brick flanking pilasters, sculpted lattice niches, deeply recessed entrance vestibule, blue triangular XMU emblem, and symmetrical **white sculpted flying-cranes & central sun bas-relief**. |
| 6 | `b-560035879` | **科学楼** | `(-29.3, -326.4)` | `(-28.0, +327.6)` | `51.2 × 49.2m` (10-pt U/C-plan, `-13.9°`) | `17.4m` parapet / `19.2m` pitched crowns | 5-story cream-white & pale granite courtyard research complex immediately east of Nanputuo Temple: exact 10-pt West-opening C/U-plan extruded cleanly with `tessellate_polygon`, crisp horizontal concrete slab bands & gridded lab windows (`_Win`) on both exterior and inner courtyard facades, signature **matte terracotta-red waterproof flat roof decks** behind cream-white parapets with rooftop stair/HVAC penthouses, paired with **warm orange-red corrugated terracotta pitched hip/gable wing roofs** on the SE projecting wing and North ridge pavilion. |

---

## 2. Reference Photo & Satellite Calibration Audit

All 6 buildings were inspected and calibrated directly against Astra's reference photography and Esri satellite imagery:
- **Guoguang 1–3 (`06_GuoguangCluster/01–03`, `00_Satellites/91_北区卫星俯视.png`)**:
  - Confirmed three parallel angled WNW–ESE (`-13.5°..-14.6°`) 3-story Jiageng long bars crowned by warm orange-red pitched terracotta roofs segmented into 6 regular bays by prominent white-stone transverse stepped gable firewalls projecting above the ridge.
  - Confirmed wall inset (`0.45m`) + eave overhang (`0.45m`) so real shadow-casting eaves stay strictly inside the exact `poly_cs2` footprint with zero neighbor overlap.
- **Keli Hall (`07_Keli_Jianwen/克立楼_01–02`, `06_GuoguangCluster/02`, `91_北区卫星俯视.png`)**:
  - Confirmed exact correspondence of the 12-pt blueprint polygon: SW cantilevered podium (`z = 14.0m`) with chamfered SW entrance corner, recessed pilotis, soaring vertical `克立樓` corner fin with top square-circle stone relief, horizontal ribbed granite upper band, West wall `廈門大學會議中心` lettering, South 2-story projecting gridded curtain bay, mid-height 6-bay finned loggia wing (`19.2m`), East step-down wing (`15.2m`), and NW diagonal-gable sculptural tower (`23.8m`) with rear terracotta roof pitch.
- **Jianwen Hall (`07_Keli_Jianwen/建文楼_01–02`, `06_GuoguangCluster/02`, `91_北区卫星俯视.png`)**:
  - Confirmed exact 8-pt footprint: main rectangular block (`49.1 × 20.8m`) + central South projecting portico (`15.0 × 6.4m`).
  - Confirmed ground-floor red-brick arched arcade piers (4 bays each side), 2F/3F/5F continuous horizontal glass ribbons vs 4F 8-bay punched windows, twin symmetrical diagonal-crested corner towers peaking toward the inner front (`21.4m`) with vertical gold `建文樓` on the East tower, orange-red pitched roof + ridge skylight between towers, side end-wall triangular pediment + semicircular balconies, and the iconic grand semicircular arch portico with white flying-cranes relief & blue triangular emblem.
- **Science Hall (`08_ScienceHall/01–02`, `06_GuoguangCluster/01`, `91_北区卫星俯视.png`)**:
  - Confirmed exact 10-pt West-opening C/U-plan right beside Nanputuo Temple: 5-story cream-white gridded lab facades, iconic matte terracotta-red flat roof decks bounded by white parapets & rooftop penthouses, plus warm orange-red corrugated terracotta pitched roofs crowning the SE wing and North pavilion.

---

## 3. Spatial Clearance & Zero-Collision Contract

- Every single building stays strictly within its official `poly_cs2` blueprint polygon (eaves achieved by insetting main wall cores `0.45m` inside `poly_cs2` so outer roof eave vertices coincide with or stay inside `poly_cs2`).
- **Minimum Clearances to Non-Cluster Neighbors (audited across all 187 other blueprint items)**:
  - `国光一号楼`: `>= 1.80m` (`b-560033667`, Tier 3), `2.99m` to `建文楼` (in-cluster).
  - `国光二号楼`: `>= 2.76m` (`b-560035880`, Tier 3), `2.95m` to `科学楼` (in-cluster).
  - `国光三号楼`: `>= 1.60m` (`b-560035874`, Tier 3).
  - `克立楼`: `>= 2.26m` (`b-560033659`, Tier 3), `8.22m` to `国光一号楼`, `17.55m` to `建文楼`.
  - `建文楼`: `>= 11.95m` (`b-560033667`, Tier 3), `2.99m` to `国光一号楼`.
  - `科学楼`: `>= 1.85m` (`b-560035880`, Tier 3), `2.95m` to `国光二号楼`, `> 30m` clear of Nanputuo Temple.
- **Lot Bounds Audit**: Cluster spans `X = [-58.80, +101.40]`, `Y = [+178.30, +357.50]` — strictly inside `[-416, +416] × [-368, +368]` (`>= 10.50m` north margin), `Z_min = 0.000m`, object origin `(0, 0, 0)`.

---

## 4. 2048×2048 5-Map CS2 PBR Trim-Atlas (`XMUTier2NorthGuoguang`)

- **CS2 `v1.7.0f1` Zero-Emissive Invariant**: `XMUTier2NorthGuoguang_Emissive.png` is **100% pure black `(0, 0, 0)`** (`assert int(emis.max()) == 0`). Zero daytime glow, zero HDR plaque bloom. All night illumination is handled natively by `XMUTier2NorthGuoguang_Win.fbx`.
- **Atlas Layout (`2048 × 2048`)**:
  - **Row 0 (`v: 0.75..1.00`)**: `GRANITE_ASHLAR_GRID`, `KELI_RIBBED_GRANITE`, `ROOF_TERRACOTTA_TILE`, `MINNAN_RED_BRICK`.
  - **Row 1 (`v: 0.50..0.75`)**: `JIANWEN_ARCH_RELIEF` (`1024×512` flying-cranes bas-relief + semicircular arch + blue XMU emblem), `PLAQUE_KELI_VERT` (`克立樓` + square-circle stone relief), `PLAQUE_JIANWEN_VERT` (gold `建文樓`), `PLAQUE_KELI_CONF` (`廈門大學會議中心`), `KELI_DENTIL_BAND` (square-circle lower podium reliefs).
  - **Row 2 (`v: 0.25..0.50`)**: `ROOF_FLAT_TERRA` (Science Hall matte terracotta flat roof membrane), `CREAM_STUCCO_CLEAN`, `GRANITE_PLINTH_DARK`, `CRIMSON_SHUTTER_TRIM`.
  - **Row 3 (`v: 0.00..0.25`)**: `GLASS_CURTAIN_BACK`, `SHADOW_LOBBY_RECESS`, `JIANWEN_ARCH_BAY_INFILL`, `DARK_METAL_COPING`.
- **Typography**: Rendered via `C:\Windows\Fonts\simkai.ttf` with crisp metallic/stone height-derived OpenGL `+Y` normals and `SnowRemove = 255` in `_ControlMask.png` on all signage, reliefs, pilotis, and shaded portico undersides.

---

## 5. Mesh, `_Win`, LOD & Export Targets

| Deliverable | Target Budget | Material Contract |
|---|---|---|
| `XMUTier2NorthGuoguang.fbx` (LOD0) | `10,000 – 28,000` verts (hard cap `< 45,000`), `0` NaN, `0` N-gons, `0` degenerate faces, outward CCW normals | Exactly `1` material named `XMUTier2NorthGuoguang` |
| `XMUTier2NorthGuoguang_Win.fbx` | Native CS2 parallax interior windows on ALL 6 buildings (Keli recessed lobby/curtain/loggia, Jianwen ribbons/punched/arcade, Guoguang 1–3, Science Hall exterior + courtyard) | Strictly **`0` materials** (`len(obj.data.materials) == 0`) |
| `XMUTier2NorthGuoguang_LOD1.fbx` | `< 45%` of LOD0 faces, preserves exact footprints, Guoguang stepped gables, Keli stepped tower/fin/curtain, Jianwen twin peaks/arch portico, Science Hall C-plan & mixed roofs | `1` material named `XMUTier2NorthGuoguang` |
| `XMUTier2NorthGuoguang_LOD2.fbx` | `< 1,200` faces, crisp iconic massing & roof silhouettes | `1` material named `XMUTier2NorthGuoguang` |
| `settings.json` | 10 `sharedAssets` entries mapping `_LOD1_*` and `_LOD2_*` to main 5 PNGs | Official CS2 `v1.7.0f1` schema |

---

## 6. Mandatory Cycles Backface-Culled QA Previews (`02_Blender_Models/P3_Tier2_NorthGuoguang/previews/`)

1. `p3t2g_01_cluster_aerial.png` — Elevated aerial overview of all 6 buildings on the campus grid with subtle reserved neighbor footprint guides proving exact blueprint alignment and zero collisions.
2. `p3t2g_02_keli_jianwen_hero.png` — Hero oblique close-range view of **克立楼** (`克立樓` vertical fin, square-circle relief, `廈門大學會議中心`, ribbed granite, glass curtain bay, diagonal tower) & **建文楼** (flying-cranes semicircular arch portico, red-brick ground arcade, twin diagonal peaks, gold `建文樓`).
3. `p3t2g_03_guoguang_science_hero.png` — Elevated 3/4 view of **国光一/二/三号楼** (3 parallel orange-red pitched roofs with rhythmic white-stone transverse stepped gables) & **科学楼** (10-pt C/U-plan courtyard with matte terracotta-red flat roof decks + warm orange-red pitched wing roofs).
4. `p3t2g_04_lods_comparison.png` — Side-by-side LOD0 / LOD1 / LOD2 visual comparison with single-sided backface culling enabled.
