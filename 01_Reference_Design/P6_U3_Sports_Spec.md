# Phase 6A — Upgrade 3: Xiamen University Sports Complex (`XMUSportsComplex` + `XMUSportsHalls`)

## 1. Architectural Overview & Real-Photo Fidelity

Upgrade 3 completes Xiamen University (Siming Campus)'s renowned southwest athletic district as **two origin-baked `(0, 0, 0)` fixed-slot CS2 v1.7.0f1 upgrade assets** that drop directly onto `XMUCampusBase` with `0.00 m` alignment error and **zero overlap** against all roads, brick walkways, and neighboring buildings.

### Asset 1: `XMUSportsComplex` (Outdoor Stadiums, Grandstands & Basketball Courts)
1. **演武场 (`w1485989278` — Yanwu Field)** & **East Grandstand (`u3_yanwu_stand`)**:
   - Blueprint footprint: `cx=-183.40, cz=+190.70` (Blender `(-183.40, -190.70)`), `178.2 m × 93.7 m`, local frame `-15.6°` (`+V` = NNE).
   - **Iconic Sky-Blue 8-Lane Synthetic Track**: Continuous arc-length UV ribbon (`#2E72A8`) with 9 razor-sharp white lane lines curving smoothly around both 180° bends, ringed by a teal-green synthetic apron (`#2C7E66`) matching `02_航拍_全场与北端楼群.webp` and `07_近景_跑道直线段及草坪交界.jpg`.
   - **Emerald Mowed-Stripe Soccer Pitch & Goals**: 18 alternating light/dark mowed stripes (`64 m × 104 m`), crisp white FIFA markings, dark charcoal north/south jump D-zones, and 3D white tubular regulation goals mounted exactly on the painted goal lines (`v = ±47.84 m`).
   - **Curved Bronze-Red Standing-Seam East Grandstand**: Seated strictly inside the `u3_yanwu_stand` reserved pad (`center=(-132.4, -204.7), 16.0 m × 96.0 m, rot=-15.6°`), featuring a grounded plinth, flanking 6-tier north/south concrete bleachers, central elevated VIP rostrum (`主席台`) with recessed dark athletic office bays & zero-material `_Win.fbx` glass windows, stout round concrete columns, and the signature **lenticular parabolic bronze-red standing-seam metal arch canopy** (`Z = 6.15..10.55 m`, closed 0.28 m watertight shell) matching `04_正面_东侧主席台与观众席.jpg`.
2. **上弦场 (`w1485932617` — Shangxian Field)** & **North Crescent Granite Amphitheater (`u3_shangxian_stand`)**:
   - Blueprint footprint: `cx=+50.30, cz=+314.20` (Blender `(+50.30, -314.20)`), `169.5 m × 85.2 m`, local frame `-1.0°`.
   - **Terracotta-Red 8-Lane Synthetic Track**: Smooth 8-lane terracotta-red oval (`#A83C32`) with crisp white lane lines, `96 m × 58 m` mowed emerald soccer pitch, and 3D white tubular goals placed exactly on the East/West goal lines.
   - **Curved Pale-Granite Amphitheater Bleachers & Ceremonial `場 弦 上` Rostrum**: Sweeping waxing-moon ("上弦") crescent (`u ∈ [-73, +73]`) hugging the exact outer curve of the red track with a uniform `1.0 m` walkway buffer and `> 4.5 m` clearance from `XMUCampusBase` roads and Jiannan Auditorium. Features 12 alternating pale Fujian granite stone seat tiers and warm terracotta-red brick walking strips (`02_斜视_弧形阶梯与边道.webp`), a continuous top crest **pale-granite & dark emerald glazed ceramic bottle-baluster parapet railing** (`04_细节_栏杆与石砌座席.webp`), a monumental 20-step central granite axial staircase, and the projecting ceremonial rostrum displaying the framed charcoal-and-gold **`場 弦 上`** traditional right-to-left calligraphic stone tablet, flanking black-and-gold vertical couplet stelae (`渐满清辉月上弦` / `日统连势汲于须`), circular XMU crest medallion, classical granite pilasters, and side access steps (`05_细节_上弦场石刻与对联.jpg`).
3. **Outdoor Blue & Green Basketball Court Matrix (8 Regulation Courts)**:
   - Two crisp `56 m × 34 m` `2×2` regulation outdoor court blocks (`NorthBlock` at `(-281.0, -116.0)` and `MiddleBlock` at `(-293.0, -162.0)`, `rot = -15.6°`), programmatically verified **11.1 m – 27.3 m clear** of every `XMUCampusBase` road/walkway and **14.5 m+ clear** of Mingpei/WangQingming.
   - Sky-blue acrylic borders & painted keys, sage-green playing courts, crisp white court markings, 16 signature XMU emerald-green steel basketball hoop standards with white backboards, and perimeter court light masts (`05_航拍_体育馆与游泳馆并列.jpg`, `03_斜视_球场方向看膜顶.png`).

### Asset 2: `XMUSportsHalls` (Mingpei Gymnasium + Wang Qingming Natatorium)
1. **明培体育馆 (`b-151338227` — Mingpei Gymnasium)**:
   - Blueprint footprint: `cx=-346.60, cz=+94.40` (Blender `(-346.60, -94.40)`), `55.8 m × 51.4 m`, East front `+U` at `-15.7°`.
   - **Vibrant Crimson-Red Pyramidal Hip Roof**: 4-slope standing-seam crimson metal roof (`Z = 14.45..21.90 m`) with short central N–S ridge and crisp white hip flashings (`05_航拍_体育馆与游泳馆并列.jpg`).
   - **Modernist Cantilevered Concrete Architecture**: Flared white concrete north/south sculptural wing-walls rising to `Z = 16.15 m` at the four corners, deep 42° angled white cantilevered seating-bowl soffit with 10 protruding structural concrete ribs per side, continuous recessed horizontal clerestory ribbon windows (`_Win.fbx`), twin grand terracotta-red brick front staircases with sloped white cheek-walls, recessed glass lobby doors with dark mullions, gleaming raised metallic gold **`明培体育馆`** calligraphy centered on the East balcony fascia (`01_正面_明培体育馆题字与台阶.jpg`), and royal-blue **`爱厦大 [Shield] 爱体育`** on the West fascia (`02_正面_两侧楼梯与首层入口.png`).
2. **王清明游泳馆 (`b-151338237` — Wang Qingming Natatorium)**:
   - Blueprint footprint: `cx=-368.60, cz=+178.10` (Blender `(-368.60, -178.10)`), `65.9 m × 46.2 m`, East front `+U` at `-20.7°`.
   - **Red-Brick Pier Colonnade & Swooping White Catenary Sky-Beam**: 12 projecting Minnan clinker red-brick vertical buttress piers framing 3-story recessed vertical window slots (`_Win.fbx`), crowned along the East roofline by the signature upward-sweeping white concave catenary sky-beam (`Z = 13.85..17.50 m`) on white brackets (`03_斜视_球场方向看膜顶.png`, `04_斜视_砖墙与室外阶梯.png`).
   - **Monumental East Entrance Portal**: Red-brick and pale-granite square portal frame housing twin cylindrical pale-grey concrete columns, recessed dark glass double doors (`_Win.fbx`) with aluminum mullions, and gleaming raised metallic gold **`王清明游泳館`** calligraphy on the pale granite lintel (`01_正面_东门与立柱.jpg`, `02_细节_王清明游泳馆金字.jpg`).
   - **Rooftop 50 m Open-Air Swimming Pool & White Tensile Canopy**: At rooftop deck `Z = 11.20 m`, a true `50 m × 23 m` 10-lane open-air swimming basin (`Z_floor = 9.70 m`, luminous turquoise mosaic tiles with 10 dark-navy T-end lane markings, warm sand-beige tiled pool deck, 20 white starting blocks, 9 floating lane lines) topped by a **zero-material `XMUSportsHalls_Wtr.fbx` water surface at `Z = 11.02 m`** tucked `0.22 m` inside the basin walls. Along the west side, 7 stepped pale-grey concrete spectator tiers sit beneath an arched white steel space-truss, **closed-shell scalloped white PTFE tensile membrane canopy**, and **twin soaring tapered white masts (`Z = 30.60 m`) with 4-pointed flared conical tent-spires & stay cables** (`05_航拍_屋顶露天泳池.jpg`, `06_细节_露天池与顶棚支撑.webp`).

---

## 2. Anti-Z-Fighting Elevation Ladder & CS2 v1.7.0f1 Technical Compliance

Every horizontal ground, track, turf, court, and entrance surface across LOD0, LOD1, and LOD2 obeys the strict anti-Z-fighting contract (`low_horiz(<0.10m) == 0`, `low_down_horiz(<0.10m) == 0`), with all perimeter edges skirted cleanly down to `Z = 0.000 m`:

| Layer | Elevation `Z` | Step Delta | Skirt Base |
|---|---|---|---|
| CS2 Native Map Terrain (backdrop only) | `0.000 m` | — | — |
| Stadium Outer Apron / Hall Entrance Plinth | `0.120 m` | `+12.0 cm` | `0.000 m` |
| 8-Lane Running Tracks / Basketball Court Pads | `0.148 m` | `+2.8 cm` | `0.120 m` / `0.000 m` |
| Yanwu Athletic Jump D-Zones | `0.162 m` | `+1.4 cm` | `0.148 m` |
| Mowed Emerald Soccer Pitches | `0.178 m` | `+3.0 cm` (over track infield) | `0.148 m` |
| Wang Qingming Rooftop Pool Floor / Water `_Wtr` / Deck | `9.700 m` / `11.020 m` / `11.200 m` | `1.32 m` water depth | Basin walls watertight |

---

## 3. Verified Asset & QA Metrics (Re-Imported FBX + 2K PNG Audit)

| File | Blender Verts | Faces | LOD Ratio | Materials | World Bounds `(X, Y, Z)` (m) | `low_h` / `low_dn` | Validation |
|---|---:|---:|---:|---|---|---:|---|
| `XMUSportsComplex.fbx` | 13,607 | 3,544 | 100.0% | `['XMUSportsComplex']` (1) | `X[-324.5..+134.6] Y[-357.2..-92.1] Z[0.00..17.00]` | `0 / 0` | PASS (`< 42k`) |
| `XMUSportsComplex_LOD1.fbx` | 4,547 | 1,204 | **34.0%** | `['XMUSportsComplex']` (1) | `X[-324.5..+134.6] Y[-357.2..-92.1] Z[0.00..11.25]` | `0 / 0` | PASS (`< 48%`) |
| `XMUSportsComplex_LOD2.fbx` | 2,285 | 620 | 17.5% | `['XMUSportsComplex']` (1) | `X[-324.5..+134.6] Y[-356.9..-92.1] Z[0.00..11.20]` | `0 / 0` | PASS (`< 1,500f`) |
| `XMUSportsComplex_Win.fbx` | 28 | 7 | — | `[]` (**0 mats**) | `X[-144.1..-123.3] Y[-222.6..-183.8] Z[0.65..6.45]` | `0 / 0` | PASS |
| `XMUSportsHalls.fbx` | 8,578 | 2,205 | 100.0% | `['XMUSportsHalls']` (1) | `X[-401.2..-314.7] Y[-216.5..-61.1] Z[0.00..30.60]` | `0 / 0` | PASS (`< 42k`) |
| `XMUSportsHalls_LOD1.fbx` | 3,406 | 879 | **39.9%** | `['XMUSportsHalls']` (1) | `X[-401.2..-314.7] Y[-216.5..-61.1] Z[0.00..30.60]` | `0 / 0` | PASS (`< 48%`) |
| `XMUSportsHalls_LOD2.fbx` | 1,470 | 381 | 17.3% | `['XMUSportsHalls']` (1) | `X[-401.2..-314.7] Y[-216.5..-61.1] Z[0.00..30.60]` | `0 / 0` | PASS (`< 1,500f`) |
| `XMUSportsHalls_Win.fbx` | 144 | 36 | — | `[]` (**0 mats**) | `X[-374.6..-318.6] Y[-213.6..-63.8] Z[0.20..12.05]` | `0 / 0` | PASS |
| `XMUSportsHalls_Wtr.fbx` | 128 | 32 | — | `[]` (**0 mats**) | `X[-382.8..-343.0] Y[-208.0..-152.5] Z[11.02..11.02]` | `0 / 0` | PASS |

- **Texture Audit (`pack_cs2_textures.py --validate`)**: `0 error(s)` on both `XMUSportsComplex` and `XMUSportsHalls`; uniform `2048×2048` across all 10 PNGs; `emis_max == 0`, `mask_B_max == 0`, `ctrl_rgb_max == 0`; `settings.json` maps all 10 `_LOD1_*` & `_LOD2_*` textures via `sharedAssets`.
- **CS2 Placement Transform**: Both assets are baked directly at World Origin `(0, 0, 0)` with Unity `Position = (0, 0, 0)`, `Rotation = (0, 0, 0)`.

---

## 4. Backface-Culled Cycles QA Render Index (`02_Blender_Models/P6_U3_Sports/previews/`)

All 8 previews were rendered from the **actual exported FBX files** overlaid onto `XMUCampusBase.fbx` using single-sided backface culling (`ShaderNodeNewGeometry.Backfacing -> Transparent BSDF`) and visually inspected:
1. `p6_u3_01_yanwu_field_aerial.png` — Yanwu sky-blue 8-lane track, emerald soccer pitch & goals, curved bronze-red East Grandstand.
2. `p6_u3_02_shangxian_amphitheater.png` — Shangxian terracotta-red track, curved pale-granite bleachers, emerald ceramic baluster parapet & central rostrum.
3. `p6_u3_02b_shangxian_tablet_closeup.png` — Macro inspection of the gold `場 弦 上` black granite tablet, flanking gold couplet stelae, XMU circular crest & granite pilasters.
4. `p6_u3_03_mingpei_and_pool_aerial.png` — Mingpei Gym crimson hip roof & twin stairs alongside Wang Qingming rooftop 50 m open-air pool (`_Wtr`) & white tensile membrane canopy with twin conical spires.
5. `p6_u3_04_halls_front_plaques_closeup.png` — Hero East perspective of Mingpei Gym, Wang Qingming Pool, and foreground blue/green outdoor basketball courts.
6. `p6_u3_04a_mingpei_plaque_closeup.png` — Macro inspection of Mingpei's raised gold `明培体育馆` calligraphy, concrete cantilever ribs & dark glass mullions.
7. `p6_u3_04b_wangqingming_plaque_closeup.png` — Macro inspection of Wang Qingming's raised gold `王清明游泳館` granite lintel, twin round columns, clinker brick portal & glass lobby mullions.
8. `p6_u3_05_topdown_campus_overlay.png` — Orthographic top-down composite with `XMUCampusBase.fbx` proving zero overlap with all campus roads, brick walkways, and reserved footprints.

---

## 5. Bilingual Localization Snippets (`en-US` & `zh-HANS`)

### `en-US`
```json
{
  "Assets.NAME[XMUSportsComplex]": "XMU Upgrade 3A - Yanwu & Shangxian Sports Fields",
  "Assets.DESCRIPTION[XMUSportsComplex]": "Iconic outdoor athletics upgrade for Xiamen University (Siming Campus), combining Yanwu Field's sky-blue 8-lane running track, mowed emerald soccer pitch, and curved bronze-red East Grandstand with Shangxian Field's terracotta-red track, sweeping pale-granite waxing-moon amphitheater bleachers, emerald ceramic baluster parapet, ceremonial 'Shangxian Field' stone tablet rostrum, and eight outdoor blue-and-green basketball courts. Attaches to XMUCampusBase at (0, 0, 0).",
  "Assets.NAME[XMUSportsHalls]": "XMU Upgrade 3B - Mingpei Gymnasium & Wang Qingming Natatorium",
  "Assets.DESCRIPTION[XMUSportsHalls]": "Signature indoor and aquatic sports halls upgrade for Xiamen University (Siming Campus), pairing Mingpei Gymnasium's vibrant crimson pyramidal hip roof, cantilevered ribbed white concrete wing fascia, twin terracotta-brick staircases, and gold calligraphy plaque with Wang Qingming Natatorium's red-brick pier colonnade, swooping white catenary sky-beam, open-air 50m rooftop swimming pool, and cable-stayed scalloped white PTFE tensile canopy crowned by twin conical spires. Attaches to XMUCampusBase at (0, 0, 0)."
}
```

### `zh-HANS`
```json
{
  "Assets.NAME[XMUSportsComplex]": "厦门大学升级3A - 演武场、上弦场与室外球场",
  "Assets.DESCRIPTION[XMUSportsComplex]": "厦门大学（思明校区）标志性户外运动场群固定槽位升级组件：完整还原演武场海天蓝八道塑胶跑道、条纹绿茵足球场及弧形紫铜红金属顶东侧主席台看台；上弦场砖红八道跑道、弧形白花岗岩叠级看台、翠绿琉璃瓶柱栏杆及“上弦场”黑石金字石刻主席台；并配套八片蓝绿配色室外标准篮球场。以世界原点 (0, 0, 0) 精准贴合 XMUCampusBase。",
  "Assets.NAME[XMUSportsHalls]": "厦门大学升级3B - 明培体育馆与王清明游泳馆",
  "Assets.DESCRIPTION[XMUSportsHalls]": "厦门大学（思明校区）核心室内外体育场馆固定槽位升级组件：涵盖明培体育馆朱红四坡屋顶、大挑檐肋板白墙、双侧红砖大台阶及金色“明培体育馆”题字，以及王清明游泳馆红砖竖向壁柱立面、白色弧形飞檐天梁、金色“王清明游泳馆”门额、屋顶50米十泳道露天蓝水泳池与白色张拉索膜弧形顶棚及双锥塔桅杆。以世界原点 (0, 0, 0) 精准贴合 XMUCampusBase。"
}
```
