# XMU Siming Campus — Phase 3 Tier 2 Canteens & Furong 3 Cluster Specification (`XMUTier2CanteensFurong`)

> **Asset Name (Pure ASCII CamelCase, Zero Underscores)**: `XMUTier2CanteensFurong`  
> **Target Game / Pipeline**: Cities: Skylines II (`v1.7.0f1`) Static Object Cluster  
> **Attachment to `XMUCampusBase`**: `Position = (0, 0, 0)`, `Rotation = (0, 0, 0)` (Campus-Origin-Centered, `Z_min = 0.00m`)  
> **Source Blueprint**: `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`  
> **Coordinate Mapping**: Blueprint `(cs2_x, cs2_z)` -> Blender `(x = cs2_x, y = -cs2_z, z = height)`

---

## 1. Scope & Building Roster (5 Tier 2 Base Buildings)

| # | Blueprint ID | Name | Blueprint Center `(cs2_x, cs2_z)` | Blender Center `(x, y)` | Plan Size & Verts | Roof / Crest Height | Photo-Calibrated Architectural Identity |
|---|---|---|---|---|---|---|---|
| 1 | `b-156166982` | **芙蓉三（芙蓉第三楼）** | `(+153.5, -131.7)` | `(+153.5, +131.7)` | `101.3 × 14.2m` (4-pt slab) | `14.9m` ridge (`15.5m` swallowtail tips) | 101m-long 3-story historic Minnan red-brick & dressed Fujian white-granite arched veranda dorm (`连拱外廊`), crowned by its iconic **5-section linked emerald-green glazed Sanchuan swallowtail Xieshan roof (`五连翠绿琉璃瓦三川燕尾歇山顶`)** (3 taller end/center pavilions + 2 linking wings), blue-white ceramic ridges, crimson gables, and arched brick entry portals. |
| 2 | `sketch-qinye` | **勤业餐厅** | `(+192.1, -176.3)` | `(+192.3, +176.8)` | `55.2 × 36.9m` (8-pt oval footprint; inscribed `51.6 × 34.4m` ellipse) | `14.1m` emerald ring (`14.8m` skylight turret) | Iconic oval 3-story dining hall: perimeter ring of massive stepped red-brick piers paired with tall white cylindrical columns carrying a sweeping curved white horizontal balcony fascia & perforated railing ring, grand curved red-brick front steps, central warm terracotta-red **`勤业餐厅`** entrance signboard, shadowed 3F curved dining arcade, **sweeping curved emerald-green glazed tiled perimeter roof ring**, and recessed central ribbed oval glass skylight atrium (`_Win`). |
| 3 | `b-560033614` | **芙蓉餐厅** | `(+310.8, +39.0)` | `(+309.3, -41.3)` | `65.9 × 41.2m` (8-pt concave multi-wing plan) | `15.5m` parapet (`16.4m` corner portal) | 3–4 story Minnan red-brick & pale architectural concrete multi-wing dining hall adhering strictly to its 8-pt concave polygon: alternating red-brick cladding & projecting pale concrete floor slab bands, recessed front entrance courtyard with **elevated 2F/3F outdoor concrete pedestrian bridge & curved planter balcony**, tall white cylindrical bridge piers, soaring pale concrete corner portal + open steel space-truss canopy, bold crimson **`芙蓉餐厅`** signage on pale stone fascia, flat concrete courtyard roof decks with MEP penthouses, and rhythmic horizontal canteen ribbon windows (`_Win`). |
| 4 | `b-154987224` | **南光餐厅** | `(+175.7, +140.0)` | `(+172.2, -142.6)` | `75.4 × 17.8m` (6-pt L-stepped slab) | `10.8m` east ridge (`9.9m` west ridge) | Beloved 2-story crisp white-stucco dining hall following its exact 6-pt stepped plan (wider east dining wing + narrower west wing): warm red-brick wainscot base (`1.35m`), signature continuous **horizontal orange-terracotta band**, rhythmic vertical white pilasters, 2F rectangular windows topped by **semicircular fanlight arch windows**, stepped curved Minnan saddle-gable end parapets (`曲线山墙`), crisp crimson **`南光餐厅`** signage above glazed entrance & steps, and orange-red corrugated terracotta pitched roof. |
| 5 | `b-560033615` | **东苑餐厅** | `(+295.5, -0.6)` | `(+295.5, +0.7)` | `36.0 × 15.7m` (4-pt slab) | `11.8m` parapet (`12.6m` rooftop vent strip) | 3-story dining hall directly north of Furong Canteen: ground floor **red-brick pier & white-granite semicircular arched colonnade** wrapping the WSW/SSW street corner + crisp projecting white entrance canopy over glazed double doors with bold crimson **`东苑餐厅`** signage; 2F–3F upper dining floors clad in vertical-grid **cream ceramic tiles** with wide rhythmic horizontal multi-pane windows (`_Win`); warm terracotta-red flat roof deck with crisp white perimeter coping & rooftop kitchen vent strip. |

---

## 2. Reference Photo & Satellite Calibration Audit

All 5 buildings were calibrated directly against Astra's curated photo library (`01_Reference_Design/P3_Tier2_Photos/09_Canteens_Furong3/`) and high-resolution Esri satellite imagery (`00_Satellites/91_北区卫星俯视.png` & `92_东区卫星俯视.png`):

1. **芙蓉三 (`b-156166982`)**: `05_芙蓉三_01_校方档案庭院侧.jpg`, `05_芙蓉三_02_楼群位置及屋面.jpg`, `05_芙蓉三_03_蓝色楼牌与门洞_待核.jpg`, `91_北区卫星俯视.png`.
   - Confirmed 5-section linked emerald-green glazed Xieshan roof rhythm (3 raised pavilions at West end, Center, East end + 2 slightly lower longitudinal linking wings) with bright blue-white ceramic ridges and curved swallowtail tips.
   - Confirmed 3 full stories of rich Minnan red brick with pale granite plinth/stringcourses and deep south-facing arched veranda colonnades (`连拱外廊`).
2. **勤业餐厅 (`sketch-qinye`)**: `02_勤业餐厅_01_正面台阶.jpg`, `02_勤业餐厅_02_弧面与侧廊.jpg`, `91_北区卫星俯视.png`.
   - Confirmed elliptical footprint (`51.6m × 34.4m` inscribed strictly inside the 8-pt blueprint polygon, CW->CCW normalized), south-southwest entrance plaza orientation facing Furong 3, alternating tapered red-brick outer piers & white cylindrical columns, sweeping curved white balcony fascia & slotted railing, warm terracotta-red **`勤业餐厅`** board, curved emerald-green glazed roof ring, recessed oval ribbed glass skylight atrium, and small ESE roof turret.
3. **芙蓉餐厅 (`b-560033614`)**: `01_芙蓉餐厅_01_入口与连桥.jpg`, `01_芙蓉餐厅_02_转角与侧墙.jpg`, `01_芙蓉餐厅_03_近期门头.jpg`, `92_东区卫星俯视.png`.
   - Confirmed exact 8-pt notched WSW street facade: projecting NW 3-story red-brick block, central recessed entrance courtyard housing the elevated 2F/3F concrete pedestrian bridge + curved planter balcony + soaring white concrete corner portal & steel space-frame canopy, bold crimson **`芙蓉餐厅`** signage on pale stone fascia, and flat weathered concrete roof decks with rooftop HVAC penthouses.
4. **南光餐厅 (`b-154987224`)**: `03_南光餐厅_01_正面.jpg`, `03_南光餐厅_02_端墙与长翼.webp`, `92_东区卫星俯视.png`.
   - Confirmed crisp white stucco + red-brick wainscot + continuous horizontal orange-terracotta band + 2F rectangular windows crowned by semicircular fanlight arch windows + stepped curved Minnan gable end walls + crimson **`南光餐厅`** signage + orange-red pitched roof.
5. **东苑餐厅 (`b-560033615`)**: `04_东苑餐厅_01_入口.jpg`, `04_东苑餐厅_02_入口上方窗列.webp`, `92_东区卫星俯视.png`.
   - Confirmed red-brick + white-granite arched ground colonnade, projecting white entrance canopy with bold crimson **`东苑餐厅`** signage, 2F–3F cream vertical-grid ceramic tiled dining facade with wide windows, and warm terracotta-red flat roof with pale perimeter parapet.

---

## 3. Spatial Clearance & Zero-Collision Audit Contract

- Every building mesh (including all roof eaves, swallowtail tips, canopies, portals, and steps) stays **strictly inside its own `poly_cs2` footprint** (with explicit analytic polygon inset checks), guaranteeing **`0` collisions against ALL 188 other blueprint items** and **`0` out-of-bounds vertices** (`[-416, +416] × [-368, +368]`, `Z_min = 0.000m`):
  - **芙蓉三 (`b-156166982`)**: `>= 1.8m` clear of `b-560033628` (East), `>= 2.5m` clear of `sketch-yifu` (逸夫楼, West), `>= 11.7m` clear of `b-156166981` (South).
  - **勤业餐厅 (`sketch-qinye`)**: inscribed oval (`rx=25.8m, ry=17.2m`, offset `(-0.5, -0.5)`) keeps `>= 0.35m` inset inside `poly_cs2`, guaranteeing `>= 1.7m` clear of `b-560033629`, `>= 3.7m` clear of `b-560033636`, and `>= 4.6m` clear of `b-560033635`.
  - **芙蓉餐厅 (`b-560033614`)**: strictly inside 8-pt concave `poly_cs2` (`0.15m` inset), guaranteeing `>= 2.0m` clear of `b-560033613`, `>= 2.55m` clear of `东苑餐厅`, and `>= 2.9m` clear of `b-560033608`.
  - **南光餐厅 (`b-154987224`)**: strictly inside 6-pt `poly_cs2` (`0.10m` eave inset), guaranteeing `>= 1.95m` clear of `b-154987220` and `>= 2.79m` clear of `b-154987227`.
  - **东苑餐厅 (`b-560033615`)**: strictly inside 4-pt `poly_cs2` (`0.10m` coping inset), guaranteeing `>= 2.3m` clear of `b-154987219`, `>= 2.55m` clear of `芙蓉餐厅`, and `>= 2.78m` clear of `b-560033616`.

---

## 4. 2048×2048 5-Map CS2 PBR Atlas (`XMUTier2CanteensFurong`)

- **CS2 `v1.7.0f1` Zero-Emissive Invariant**: `XMUTier2CanteensFurong_Emissive.png` is **100% pure black `(0, 0, 0)`** (`assert int(emis.max()) == 0`). Zero daytime bloom or plaque glow; all nighttime illumination comes exclusively from native CS2 `_Win.fbx` parallax windows.
- **5 Maps**:
  - `XMUTier2CanteensFurong_BaseColor.png` (`2048×2048 RGBA`, `A = 255`)
  - `XMUTier2CanteensFurong_Normal.png` (`2048×2048 RGB`, OpenGL `+Y`)
  - `XMUTier2CanteensFurong_MaskMap.png` (`2048×2048 RGBA`: `R = Metal`, `G = Coat`, `B = 0`, `A = Glossiness`)
  - `XMUTier2CanteensFurong_ControlMask.png` (`2048×2048 RGBA`: `RGB = 0`, `A = SnowRemove`, `255` on shaded arcades, under-bridges, verandas, louvers & signage plaques)
  - `XMUTier2CanteensFurong_Emissive.png` (`2048×2048 RGB`, strictly all `0`)
- **Daylight High-Contrast Signage (`simhei.ttf` / `simkai.ttf`, `0` emissive)**:
  - **`芙蓉餐厅`** (bold crimson on pale architectural stone fascia)
  - **`勤业餐厅`** (bold warm-ivory/gold lettering on warm terracotta-red framed entrance board)
  - **`南光餐厅`** (bold crimson calligraphic lettering on crisp pure-white stucco)
  - **`东苑餐厅`** (bold crimson calligraphic lettering on warm-white entrance fascia)

---

## 5. Mesh, `_Win`, LOD & Export Targets

| Deliverable | Target Budget | Material Contract |
|---|---|---|
| `XMUTier2CanteensFurong.fbx` (LOD0) | `18,000 – 32,000` verts (hard cap `< 45,000`), `0` NaN, `0` N-gons, `0` degenerate faces, outward CCW normals | Exactly `1` material named `XMUTier2CanteensFurong` |
| `XMUTier2CanteensFurong_Win.fbx` | Native CS2 night-only parallax windows across all 5 buildings (Qinye curved glazing & oval skylight, Furong Canteen ribbons & entry, Nanguang 2F fanlight arches & entry, Dongyuan colonnade & upper dining windows, Furong 3 veranda windows) | Strictly **`0` materials** (`len(obj.data.materials) == 0`) |
| `XMUTier2CanteensFurong_LOD1.fbx` | `< 45%` of LOD0 faces, preserves 5-pavilion emerald Furong 3 roof, oval emerald Qinye ring + skylight, Furong bridge/portal, Nanguang stepped pitched roof & Dongyuan colonnade | `1` material named `XMUTier2CanteensFurong` |
| `XMUTier2CanteensFurong_LOD2.fbx` | `< 1,400` faces, clean iconic roofs & silhouettes | `1` material named `XMUTier2CanteensFurong` |
| `settings.json` | 10 `sharedAssets` entries mapping `_LOD1_*` and `_LOD2_*` to main 5 PNGs | Official CS2 `v1.7.0f1` schema |

---

## 6. Cycles Single-Sided Backface-Culled QA Views (`02_Blender_Models/P3_Tier2_CanteensFurong/previews/`)

1. `p3t2c_01_cluster_aerial.png` — East/North campus aerial overview of all 5 buildings over subtle blueprint footprint guides verifying exact coordinates & zero collisions.
2. `p3t2c_02_qinye_furong3_hero.png` — Hero oblique close-range view showcasing **勤业餐厅** (oval emerald roof ring, ribbed oval glass skylight, sweeping white fascia, red-brick piers & white columns, curved steps, `勤业餐厅` board) AND **芙蓉三** (101m 5-section emerald Sanchuan swallowtail Xieshan roof & 3-story red-brick arched verandas).
3. `p3t2c_03_furong_nanguang_dongyuan_hero.png` — Dual close-range hero showcase inspecting **芙蓉餐厅** (8-pt multi-wing, recessed entrance plaza, elevated pedestrian bridge & curved planter balcony, monumental concrete corner portal & steel truss canopy, `芙蓉餐厅` sign), **东苑餐厅** (red-brick arched colonnade, white canopy, `东苑餐厅` sign, cream tiled upper floors, warm flat roof), AND **南光餐厅** (crisp white stucco, red-brick wainscot, orange-terracotta stripe, 2F fanlight arch windows, curved Minnan gables, orange-red pitched roof, `南光餐厅` sign).
4. `p3t2c_04_lods_comparison.png` — Side-by-side LOD0 / LOD1 / LOD2 visual comparison with single-sided backface culling enabled.
