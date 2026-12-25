# XMU Siming Campus — Phase 3 Tier 2 Nanqiang & Core Cluster Specification (`XMUTier2NanqiangCore`)

> **Asset Name (Pure ASCII CamelCase, Zero Underscores)**: `XMUTier2NanqiangCore`  
> **Target Game / Pipeline**: Cities: Skylines II (`v1.7.0f1`) Static Object Cluster  
> **Attachment to `XMUCampusBase`**: `Position = (0, 0, 0)`, `Rotation = (0, 0, 0)` (Campus-Origin-Centered, `Z_min = 0.00m`)  
> **Source Blueprint**: `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`  
> **Coordinate Mapping**: Blueprint `(cs2_x, cs2_z)` -> Blender `(x = cs2_x, y = -cs2_z, z = height)`

---

## 1. Scope & Building Roster (5 Tier 2 Base Buildings)

| # | Blueprint ID | Name | Blueprint Center `(cs2_x, cs2_z)` | Blender Center `(x, y)` | Plan Size & Verts | Roof / Crest Height | Photo-Calibrated Architectural Identity |
|---|---|---|---|---|---|---|---|
| 1 | `b-1345636219` | **庄汉水楼（南强二）** | `(-125.5, -84.3)` | `(-125.5, +84.3)` | `89.0 × 18.5m` (10-pt L+staggered slab) | `19.5m` parapet (`22.2m` stair headhouses) | 5F pale cream-white concrete & warm coral-terracotta open-corridor spandrels, lush planted green flat rooftop garden, white vertical piers, rooftop stair headhouses & vent fins, elevated covered skybridge link to 中排, bold vertical metallic gold **`莊漢水樓`** signage on the projecting SW stair-tower South end wall. |
| 2 | `b-1345636218` | **南强·中排** | `(-140.2, -56.6)` | `(-140.2, +56.6)` | `51.4 × 11.7m` (6-pt stepped slab) | `16.0m` parapet (`18.4m` stair headhouse) | Matching 4F pale cream-white & coral-terracotta South open-corridor slab, crisp white full-height vertical piers, planted lush green flat rooftop garden framed by white parapet & concrete border walkway, white rooftop louver fins. |
| 3 | `b-1345636217` | **南强·南排** | `(-139.3, -35.1)` | `(-139.3, +35.1)` | `40.4 × 11.3m` (4-pt slab) | `16.0m` parapet (`18.2m` stair headhouse) | Matching 4F pale cream-white & coral-terracotta South open-corridor slab, crisp white piers, planted lush green flat rooftop garden with concrete parapet border & rooftop headhouse. |
| 4 | `b-154987228` | **自钦楼** | `(+198.1, +66.1)` | `(+198.1, -66.1)` | `42.8 × 26.3m` (19-pt complex curved plan) | `15.5m` curved canopy (`17.4m` central circular rotunda crown) | Student Activity Center: sweeping J-shaped cantilevered cream-stone roof canopy wrapping the straight SSE colonnade (`e09`) and curving around the ESE main entrance (`e10..e13`), supported by monumental full-height cylindrical pale-stone columns; recessed full-height curved dark-mullion glass entrance drum (`_Win`) with curved 1F entrance canopy; flanking curved warm-terracotta red-brick cylinder drum (`e14..e16`) featuring the iconic circular porthole window; tall sculpted vertical scored-stone fin wall with curved top arch opening & vertical **`自欽樓`** calligraphy; 1F semicircular red-brick annex bay on the SSE side; NW quarter-circle auditorium fan wing & NE stepped-pier terracotta-roof wing. |
| 5 | `sketch-yifu` | **逸夫楼** | `(+74.4, -139.9)` | `(+74.4, +139.9)` | `52.0 × 15.2m` (4-pt slab) | `22.5m` ridge (`23.8m` West granite signage tower) | 6F International Academic Exchange Center: white scored Fujian granite structural frame & corner stair/signage tower at the West end (`e03`), bold vertical bronze-gold **`逸夫樓`** (South corner face) and **`國際學術交流中心`** (West end wall); recessed deep crimson red-brick window bays with dark horizontal ribbon glazing (`_Win`) and 6F recessed clerestory band; orange-red double-pitched corrugated terracotta hipped roof with white ridge cap (confirmed in `05_芙蓉三_02_楼群位置及屋面.jpg`); grand arched cream-stone porte-cochère entrance canopy with twin fluted Ionic columns, ribbed pergola-vault soffit, stone steps, and blue triangular emblem crest projecting cleanly into the wide SSW courtyard (`>31m` clear of `b-156166981`). |

---

## 2. Reference Photo & Satellite Calibration Audit

All 5 buildings were calibrated directly against Astra's curated photo library and high-resolution Esri satellite imagery:
- **Nanqiang Cluster**: `04_NanqiangCluster/01_庄汉水楼_题字与外廊.webp`, `02_南强楼群_斜俯视与连廊.jpg`, `03_南强中排与南排_反向斜视.webp`, `04_南强楼群_校方航拍近端.jpg`, `00_Satellites/91_北区卫星俯视.png`.
  - Confirmed exact placement of vertical gold **`莊漢水樓`** on the narrow (`4.7m` wide) South-facing end wall (`e00`) of the projecting SW L-hook stair tower of `b-1345636219`, flanked on its West edge by open coral-terracotta-railed stair balconies.
  - Confirmed lush green planted rooftop gardens inside white concrete perimeter curbs on all 3 slabs, plus the elevated 3-story covered skybridge connecting `b-1345636219` (`V=+12.26m`) and `b-1345636218` (`V=+2.66m`) around `U=+9.6..+13.6m` in the shared `+12.5°` local axis.
- **Ziqin Hall (`b-154987228`)**: `05_Ziqin_Yifu/自钦楼_01_弧形入口与双柱.jpg`, `自钦楼_02_侧翼与入口衔接.jpg`, `00_Satellites/92_东区卫星俯视.png`.
  - Confirmed from `92_东区卫星俯视.png` that the straight colonnade runs along the South-Southeast edge (`e09: v09->v10`, `25.3m`), sweeping smoothly into the curved entrance canopy & twin soaring cylindrical columns over the curved glass entrance drum facing **East-Southeast** (`e10..e13`), with the curved red-brick cylinder + circular porthole + **`自欽樓`** vertical cream-stone fin immediately to its Northeast (`e14..e16`), central circular rotunda tower above, NW quarter-circle fan auditorium (`e00..e06`), and NE stepped-pier terracotta-roof wing (`e17..e18`).
- **Yifu Building (`sketch-yifu`)**: `05_Ziqin_Yifu/逸夫楼_01_端墙题字与长翼.webp`, `逸夫楼_02_正门雨篷与窗列.webp`, `09_Canteens_Furong3/05_芙蓉三_02_楼群位置及屋面.jpg`, `00_Satellites/91_北区卫星俯视.png`.
  - Confirmed West granite tower (`e03`), East-West double-pitched orange-red corrugated roof with pale ridge cap, South-facing ribbon windows & grand arched porte-cochère projecting SSW at `t=0.22..0.44` along `e00` (where distance to `b-156166981` is `31–41m`), and strict flush East end (`e01`) maintaining `>2.0m` clearance to `b-156166982` (芙蓉三).

---

## 3. Spatial Clearance & Zero-Collision Contract

- All 5 primary volumes strictly adhere to their exact `poly_cs2` footprint polygons (tessellated analytically with `mathutils.geometry.tessellate_polygon` for concave flat roofs and verified CCW outward normals).
- **Clearances to Nearest Non-Cluster Neighbors**:
  - Nanqiang 3 slabs: `>= 11.10m` to `b-156165998`, `>= 12.94m` to `b-chengfeng` (成枫楼), `>= 19.68m` to `b-156165997` (化学楼), `>= 20.95m` to `b-409154036` (图书馆). The elevated skybridge between `b-1345636219` and `b-1345636218` stays strictly inside the interior Nanqiang courtyard (`> 20m` from all non-Nanqiang buildings).
  - Ziqin Hall: `>= 17.72m` to `b-154987219` and `>= 20.52m` to `w177695044` (芙蓉湖); cantilevered J-canopy stays within `1.5m` of `poly_cs2`.
  - Yifu Building: `2.49m` to `b-156166982` (芙蓉三) on the East end (zero Eastward overhang beyond `0.25m` coping); porte-cochère projects `7.2m` SSW at `t=0.22..0.44` where `b-156166981` is `31–41m` away.
- **Lot Bounds Audit**: All vertices strictly within `[-416, +416] × [-368, +368]`, `Z_min = 0.000m`.

---

## 4. 2048×2048 5-Map CS2 PBR Trim-Atlas (`XMUTier2NanqiangCore`)

- **CS2 `v1.7.0f1` Zero-Emissive Invariant**: `XMUTier2NanqiangCore_Emissive.png` is **100% pure black `(0, 0, 0)`** (`assert int(emis.max()) == 0`). Nighttime window glow is delegated exclusively to native CS2 `_Win.fbx` parallax interiors.
- **5 Maps**:
  - `XMUTier2NanqiangCore_BaseColor.png` (`2048×2048 RGBA`, `A = 255`)
  - `XMUTier2NanqiangCore_Normal.png` (`2048×2048 RGB`, OpenGL `+Y` derived from procedural architectural heightmaps)
  - `XMUTier2NanqiangCore_MaskMap.png` (`2048×2048 RGBA`: `R = Metallic`, `G = Coat`, `B = 0`, `A = Glossiness`)
  - `XMUTier2NanqiangCore_ControlMask.png` (`2048×2048 RGBA`: `RGB = 0`, `A = SnowRemove`, `255` on shaded under-canopies, corridors, curtain walls, louvers & vertical calligraphy plaques)
  - `XMUTier2NanqiangCore_Emissive.png` (`2048×2048 RGB`, strictly all `0`)
- **Typography**: Uses `C:\Windows\Fonts\simkai.ttf` rendered at supersampled resolution with crisp metallic bronze-gold/silver relief normals and high-contrast drop shadows for:
  - `莊漢水樓` (`PLAQUE_ZHUANG`)
  - `自欽樓` (`PLAQUE_ZIQIN`)
  - `逸夫樓` (`PLAQUE_YIFU_MAIN`)
  - `國際學術交流中心` (`PLAQUE_YIFU_INTL`)

---

## 5. Mesh, `_Win`, LOD & Export Targets

| Deliverable | Target Budget | Material Contract |
|---|---|---|
| `XMUTier2NanqiangCore.fbx` (LOD0) | `10,000 – 28,000` verts (hard cap `< 45,000`), `0` NaN, `0` N-gons, `0` degenerate faces, outward CCW normals | Exactly `1` material named `XMUTier2NanqiangCore` |
| `XMUTier2NanqiangCore_Win.fbx` | Native CS2 parallax interior window quads on all 5 buildings (including Ziqin curved glass drum & Yifu ribbon bays) | Strictly **`0` materials** (`len(obj.data.materials) == 0`) |
| `XMUTier2NanqiangCore_LOD1.fbx` | `< 45%` of LOD0 faces, preserves exact footprints, green roofs, Ziqin canopy/drum/cylinders & Yifu roof/porte-cochère | `1` material named `XMUTier2NanqiangCore` |
| `XMUTier2NanqiangCore_LOD2.fbx` | `< 1,200` faces, crisp iconic massing silhouettes & roof colors | `1` material named `XMUTier2NanqiangCore` |
| `settings.json` | 10 `sharedAssets` entries mapping `_LOD1_*` and `_LOD2_*` to main 5 PNGs | Official CS2 `v1.7.0f1` schema |

---

## 6. Cycles Backface-Culled QA Views (`02_Blender_Models/P3_Tier2_NanqiangCore/previews/`)

1. `p3t2n_01_cluster_aerial.png` — Overview of all 5 buildings across the campus lot with subtle reserved footprint guides verifying exact blueprint positioning & zero collisions.
2. `p3t2n_02_nanqiang_greenroofs_hero.png` — Hero oblique closeup of the 3 Nanqiang slabs (`庄汉水楼`, `中排`, `南排`) showcasing lush planted green flat roofs, coral-terracotta open corridors, skybridge, rooftop headhouses, and vertical gold `莊漢水樓` signage.
3. `p3t2n_03_ziqin_yifu_hero.png` — Dual hero split / close-range showcase (or crisp dual-camera composite) clearly inspecting **both** 自钦楼's sweeping curved canopy, twin cylindrical columns, curved glass drum, red-brick porthole cylinder & `自欽樓` fin **and** 逸夫楼's white granite frame, crimson brick bays, orange-red pitched roof, arched porte-cochère & `逸夫樓` / `國際學術交流中心` plaques.
4. `p3t2n_04_lods_comparison.png` — Side-by-side LOD0 / LOD1 / LOD2 visual integrity comparison with single-sided backface culling enabled.
