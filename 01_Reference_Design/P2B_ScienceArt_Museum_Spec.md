# Phase 2B-1 Architectural & CS2 Engineering Spec: Furong Lake South Bank Twin Landmarks

> **Lane**: 2B-1 (Furong Lake South Bank Twin Hero Landmarks)  
> **Assets**: `XMUScienceArtCenter` (`b-154987231`) & `XMUAnthropologyMuseum` (`b-155906957`)  
> **Blueprint Source**: `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`  
> **Target Engine**: Cities: Skylines II (`v1.7.0f1+`), 1u = 1m, Pure ASCII CamelCase (zero underscores in base names)

---

## 1. Blueprint Calibration & Coordinate Mapping

Both assets strictly obey the verified CS2 campus coordinate convention:
- **Blender local space**: `1u = 1m`, origin `(0, 0, 0)` at ground bounding-box center, bottom `Z = 0.0m`, primary front facade facing `-Y` (exported via `axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_NONE', bake_space_transform=True` so Blender `-Y` becomes CS2 `+Z`).
- **Blueprint Transform**: For each blueprint item (`cs2_x, cs2_z, rot_y_deg`), un-rotating `poly_cs2` around `(cs2_x, cs2_z)` by `-rot_y_deg` yields exact local CS2 `(lx, lz)` and Blender `(x = lx, y = -lz)`.

| Asset Name | Blueprint ID | Blueprint `(cs2_x, cs2_z)` | `rot_y_deg` | Exact Target Footprint (`W × D × H`) | BBox-to-Centroid Local Offset `(ΔX, ΔZ_cs2)` | Sub-Meshes |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `XMUScienceArtCenter` | `b-154987231` | `(38.7, 101.6)` | `+14.0°` | `104.9m × 64.6m × 24.8m` | `(+5.13m, +5.55m)` | `_Win.fbx`, `_LOD1.fbx`, `_LOD2.fbx` |
| `XMUAnthropologyMuseum` | `b-155906957` | `(81.4, 150.7)` | `-7.9°` *(+180° = `172.1°` for `-Y` North front)* | `49.8m × 19.2m × 15.6m` | `(+0.07m, +0.22m)` | `_Win.fbx`, `_LOD1.fbx`, `_LOD2.fbx` |

---

## 2. Asset 1 — `XMUScienceArtCenter` (科学艺术中心 / 恩明楼)

### 2.1 Photographic & Aerial Evidence Calibration
Calibrated against all 9 files in `01_Reference_Design/P2_Hero_Photos/05_ScienceArtCenter/`:
- `02_正面大台阶.jpg`, `03_入口侧视与曲线基座.jpg`, `05_侧面斜视与屋面构件.webp`: Grand ceremonial stepped plaza staircase with sculptural scalloped wing-walls, overhanging flat white concrete portico with dark louvered soffit, tall ringed white cylindrical columns, soaring white triangular truss gable (`廈門大學科學藝術中心` mahogany-gold plaque + circular bronze medallion + cantilevered peak sun-visor + 9 angled white structural rib-fins over mini Minnan skylight canopy), and twin upturned split emerald-green glazed roof peaks.
- `04_芙蓉湖对岸全景.jpg`: Straight ~100m North (`+Y`) Furong Lake waterfront elevation with 2-story glass curtain wall, rhythmic colonnade, mid-level horizontal white cantilevered terrace band, soaring concave roof with 9 vertical white structural ribs along the high saddle ridge, and sweeping upturned East Minnan roof tail.
- `06_屋面高位斜俯视.webp`, `07_湖侧屋顶与平台.jpg`, `90_中南区卫星俯视.png`, `00_official_guidemap.png`, `00_official_roadplan.png`: Exact 25-vertex contour (`104.9m × 64.6m`), SW sweeping circular-arc flat roof terrace & colonnade drum wrapping onto the `-Y` South Furong Rd facade (with South entrance stairs & louvered pergola), recessed rectangular central rooftop sky-court atrium, and East semicircular 2-story panoramic glass drum tucked beneath the sweeping emerald roof.

### 2.2 Geometric Architecture Breakdown
1. **Exact Blueprint Podium & Curved Colonnade Drum (`Z = 0.0 -> 10.2m`)**:
   - **West Ceremonial Staircase (`X = -52.4 -> -41.2m, Y = -12.0 -> +22.0m`)**: 24-step granite grand stair with darker inlaid step runner bands + symmetric sculptural scalloped white stone wing-walls rising from `Z = 0.0` to entrance podium `Z = 3.0m`.
   - **SW & South Sweeping Curved Colonnade Base (`-Y` Front, `X = -52.4 -> +22.5m, Y = -32.3 -> -16.5m`)**: Exact curved white stone/concrete circular-arc podium following `b-154987231`, with open flat light-gray stone roof terrace (`Z = 9.6m`), continuous curved white rim fascia, tall rhythmic ringed white cylindrical columns (`Z = 0.0 -> 9.6m`), recessed 2-story dark-mullioned curved glass curtain wall, and South arrival steps + white louvered portico facing Furong Rd.
   - **North Furong Lake Waterfront (`+Y` Back, `X = -51.4 -> +48.4m, Y = +26.5 -> +32.3m`)**: Straight 2-story panoramic waterfront curtain wall behind rhythmic tall white structural columns, cantilevered horizontal mid-slab balcony (`Z = 5.4m`), and overhanging waterfront eave (`Z = 9.8m`).
   - **East Curved Panoramic Glass Drum (`X = +44.5 -> +52.4m, Y = -10.9 -> +25.0m`)**: Sweeping curved 2-story glass rotunda with crisp white horizontal spandrel bands and dark vertical mullions beneath the sweeping roof overhang.
2. **Sculptural Steep Concave Emerald-Green Glazed Roof (`Z = 10.2 -> 24.8m`)**:
   - **High Twin-Peak Concave Saddle Hall (`X = -32.5 -> +6.0m`, ridge `Y = +4.5m`)**: Split twin sweeping concave roof wings separated by a `1.4m` central sky-slot, rising sharply (`~65°–72°` near apex) to twin upturned crescent tips (`Z = 24.8m` front peak, dipping gracefully to `21.6m` saddle, rising to `22.9m` rear peak).
   - **Exposed White Curved Structural Rib-Fins**: 9 bold curved white concrete rib-fins standing proud on BOTH North (`+Y`) and South (`-Y`) steep concave slopes, plus bold curved white gable verge beams.
   - **Recessed Upper Roof Sky-Court (`X = +6.0 -> +24.0m`)**: Stepped white structural louver beams over recessed rooftop atrium glass.
   - **East Sweeping Concave Hipped Roof Tail (`X = +6.0 -> +52.4m`)**: Smoothly tapering emerald-green glazed roof flaring out to upturned Minnan eave corners over the East glass rotunda.
3. **Iconic Front Triangular White Geometric Truss Gable (`X = -32.5m`, facing `-X`)**:
   - Curved white outer triangular concrete frame, cantilevered rectangular white sun-visor (`Z = 20.8m`), circular sculpted dark bronze medallion (`Ø 2.5m`, `Z = 18.7m`), horizontal dark-mahogany plaque with crisp gold-cyan KaiTi calligraphy **`廈門大學科學藝術中心`** (`Z = 16.5m`), 3-tier white geometric concrete truss grid, recessed triangular glazing (`_Gls` + `_Win`), and 9 diagonal sweeping white ribs descending onto the mini pitched entrance skylight roof (`Z = 10.3 -> 12.2m`) with red terracotta gable detail.
4. **Sub-Mesh (Zero Materials — CS2 v1.7.0f1 Native Day-OFF / Night-ON Parallax)**:
   - `XMUScienceArtCenter_Win.fbx`: Parallax interior window quads across the front double-height exhibition lobby curtain wall (2 stories × 12 rhythmic bays), front triangular truss gable tiers, North lakefront curtain wall, SW curved drum curtain wall, South gallery, and East panoramic rotunda.
   - **`_Emissive.png` Policy (CS2 `v1.7.0f1` Engine Calibration)**: 100% pure black `(0, 0, 0)` to avoid CS2 StaticObject `DecorativeLight (34)` 24/7 `Intensity=5.0` daytime HDR blowout & plaque washout; nighttime illumination is driven natively by `_Win.fbx`.

### 2.3 2048×2048 5-Map PBR Trim-Atlas (`XMUScienceArtCenter_*.png`)
| UV Region | Pixel Rect `(x0, y0, x1, y1)` (PIL top-down) | UV `(u0, v0, u1, v1)` (Blender bottom-up) | PBR & Emissive Spec |
| :--- | :---: | :---: | :--- |
| `EMERALD_ROOF` | `(0, 0, 1024, 1024)` | `(0.006, 0.506, 0.494, 0.994)` | Deep emerald-green glazed cylindrical tile ribs + bright emerald eave accent, high glossiness (`A=178`), coat (`G=120`), strong tile corrugation OpenGL normal |
| `WHITE_CONCRETE` | `(1024, 0, 2048, 1024)` | `(0.506, 0.506, 0.994, 0.994)` | Crisp architectural off-white fair-faced concrete/stone panel seams, matte-satin (`A=68`), warm subtle ambient uplight glow at lower band in `_Emissive` |
| `WHITE_UPLIT` | `(0, 1024, 512, 1536)` | `(0.006, 0.256, 0.244, 0.494)` | White architectural columns & triangular gable structural truss beams with warm amber architectural uplight gradient in `_Emissive`, SnowRemove `A=255` |
| `TERRACE_PAVER` | `(512, 1024, 1024, 1536)` | `(0.256, 0.256, 0.494, 0.494)` | Light silver-gray large-format stone pavers for curved SW roof terrace & grand plaza landings, matte (`A=55`) |
| `STAIR_GRANITE` | `(1024, 1024, 1536, 1536)` | `(0.506, 0.256, 0.744, 0.494)` | Warm gray Fujian granite stair treads with dark-gray inlaid vertical runner bands (`02_正面大台阶.jpg`), horizontal step-edge normal |
| `WOOD_SOFFIT` | `(1536, 1024, 2048, 1536)` | `(0.756, 0.256, 0.994, 0.494)` | Dark bronze-brown ribbed louvered ceiling soffit underneath overhanging portico eaves, SnowRemove `A=255`, warm linear ceiling cove lights in `_Emissive` |
| `PLAQUE_SCIART` | `(0, 1536, 1024, 1792)` | `(0.006, 0.131, 0.494, 0.244)` | Dark mahogany plaque with sharp KaiTi calligraphy **`廈門大學科學藝術中心`** in luminous turquoise-gold + subtle night backlight in `_Emissive` |
| `BRONZE_MEDALLION` | `(0, 1792, 512, 2048)` | `(0.006, 0.006, 0.244, 0.119)` | Sculpted circular bronze relief emblem (`Metallic=210`, `Gloss=150`) with spiral/cloud carving normal |
| `DARK_MULLION` | `(512, 1792, 1024, 2048)` | `(0.256, 0.006, 0.494, 0.119)` | Dark anodized aluminum curtain-wall mullions & frames (`Metallic=185`, `Gloss=165`), SnowRemove `A=255` |
| `LOBBY_INTERIOR` | `(1024, 1536, 1536, 2048)` | `(0.506, 0.006, 0.744, 0.244)` | Warm wood-paneled exhibition lobby backdrop visible behind `_Gls` curtain walls, rich golden-amber night glow in `_Emissive`, SnowRemove `A=255` |
| `EMERALD_ACCENT` | `(1536, 1536, 2048, 1792)` | `(0.756, 0.131, 0.994, 0.244)` | Vibrant jade-emerald glazed border tiles & upturned roof ridge trim (`Gloss=195`, `Coat=140`) |
| `MINNAN_GABLE_RED` | `(1536, 1792, 2048, 2048)` | `(0.756, 0.006, 0.994, 0.119)` | Warm Minnan terracotta-crimson gable panel & skylight accent detail (`05_侧面斜视与屋面构件.webp`) |

---

## 3. Asset 2 — `XMUAnthropologyMuseum` (人类博物馆 / 博学楼, 1923)

### 3.1 Photographic & Historical Calibration
Calibrated against all 7 files in `01_Reference_Design/P2_Hero_Photos/09_AnthropologyMuseum/`:
- `02_北面全景.jpg`, `03_中央拱券与题匾.jpg`, `04_门廊斜视.jpg`: 3-story pale warm Fujian dressed granite ashlar masonry, central entrance portico with **5 semicircular granite arches** (center main glazed double-door entrance on granite steps + 4 flanking recessed balustrade arches + side plaques `朱子学会` & `国学研究院`), iconic jet-black-and-gold plaque **`廈門大學人類博物館`**, 2F open classical **5-column / 6-bay colonnade loggia** with central semicircular fanlight window behind, 3F recessed colonnade gallery, flanking solid granite wing bays with tall wrought-iron/crimson-shuttered windows, and **two historic bronze cannons mounted on stepped Fujian granite plinths** + classic white heritage lamp posts flanking the entrance path.
- `05_门廊夜间照明.jpg` (6K Night Reference): Signature warm golden-amber night glow bathing all 1F archways, 2F 6-bay colonnade loggia (6 glowing cylindrical hanging amber lanterns), and 3F recessed loggia, paired with cool-white glowing museum foyer doorway and crisp white plaza lamp heads.
- `06_历史全貌.jpg`, `00_official_guidemap.png`, `90_中南区卫星俯视.png`: Exact symmetric **H-plan (`49.8m × 19.2m`)** — central `31.6m × 12.8m` 3-story wing flanked by two projecting `9.1m × 19.2m` 3-story end pavilions with stepped decorative Fujian/Dutch stone gables, pointed-arch 3F end attic windows, rear 3F full-width colonnade veranda with central classical pediment, and warm orange-red pitched cross-gabled terracotta roofs.

### 3.2 Geometric Architecture Breakdown
1. **3-Story H-Plan Fujian Granite Masonry (`49.8m × 19.2m`, eave `Z = 12.1m`)**:
   - Raised dressed granite plinth (`Z = 0.0 -> 0.55m`), 1F (`0.55 -> 4.45m`), 2F (`4.45 -> 8.35m`), 3F (`8.35 -> 12.10m`) with continuous molded granite floor belt-courses, corner quoins, and overhanging classical dentil roof cornice.
   - **Front Central Entrance Portico (`-Y`, `X ∈ [-10.0, +10.0]`, projecting to `Y = -7.35m`)**:
     - **1F**: 5 true semicircular carved-granite arches (`R = 1.45m` center entrance, `R = 1.32m` flanking 4 bays), granite entrance steps (`3` risers), stone balustrade railings inside the 4 flanking arches, recessed inner gallery wall with crimson-shuttered windows & arched wrought-iron glazed entrance doors, plus the two flanking vertical commemorative plaques.
     - **Plaque Band (`Z = 4.45 -> 5.45m`)**: Proud chamfered jet-black lacquer plaque **`廈門大學人類博物館`** (`7.4m × 1.05m`, `simkai.ttf` gold calligraphy).
     - **2F Classical Loggia (`Z = 5.45 -> 8.35m`)**: Recessed `1.9m` deep gallery fronted by 5 slender chamfered classical granite columns (with molded bases & Doric capitals), low stone balustrade parapet wall, central arched fanlight window + crimson gallery doors on back wall, and **6 hanging glowing amber cylinder lanterns**.
     - **3F Recessed Loggia (`Z = 8.35 -> 11.95m`)**: Matching recessed upper gallery with classical stone piers/columns, low parapet, and **6 hanging glowing amber lanterns**.
   - **Symmetrical West & East Projecting End Pavilions (`X ∈ [-24.9, -15.8]` & `[+15.8, +24.9]`, `Y ∈ [-9.6, +9.6]`)**:
     - Rhythmic tall windows with granite lintels/sills & **crimson louvered wooden shutters** on 1F, 2F, 3F across front (`-Y`), rear (`+Y`), and outer side (`±X`) facades.
     - Stepped decorative classical Fujian gable parapets (`Z = 12.1 -> 15.8m`) with corner urn/step finials and iconic pointed-arch 3F attic windows (`06_历史全貌.jpg`).
   - **Rear Elevation (`+Y`)**: Historic 9-bay Bo Xue Lou facade with arched rear doorway, symmetrical 1F/2F crimson-shuttered windows, full-width 3F open colonnaded veranda with granite balustrade, and central decorative triangular stone roof pediment.
2. **Warm Orange-Red Pitched Cross-Gable Terracotta Roof (`Z = 12.1 -> 15.6m`)**:
   - East-West pitched main roof over the central wing cleanly intersecting two North-South pitched gabled roofs over the West & East projecting end wings, finished with crisp white-stuccoed Minnan roof ridges.
3. **Forecourt Heritage Props (Strictly Inside `Y ∈ [-9.6, +9.6]` Footprint)**:
   - Granite-paved central entrance path (`X ∈ [-3.2, +3.2], Y ∈ [-9.5, -7.35]`).
   - **Two Historic Bronze Cannons on Stepped Granite Plinths** at `x = ±7.4m, y = -8.2m`: Multi-tier trapezoidal granite masonry pedestals (`2.5m × 1.6m × 1.15m`) with 4 stone corner bollards + tapered dark-patina bronze cannon barrels (`2.3m` long, flared muzzle ring, breech cascabel, pitched `+14°` upward facing outward).
   - **Two Classic White Heritage Lamp Posts** at `x = ±4.8m, y = -8.4m` (`3.3m` tall) with glowing lantern heads.
4. **Sub-Mesh (Zero Materials)**:
   - `XMUAnthropologyMuseum_Win.fbx`: Parallax interior window quads for all 1F–3F window bays across all 4 elevations + central 1F arched doorway & 2F arched fanlight.

### 3.3 2048×2048 5-Map PBR Trim-Atlas (`XMUAnthropologyMuseum_*.png`)
| UV Region | Pixel Rect `(x0, y0, x1, y1)` | UV `(u0, v0, u1, v1)` | PBR & Emissive Spec |
| :--- | :---: | :---: | :--- |
| `GRANITE_ASHLAR` | `(0, 0, 1024, 1024)` | `(0.006, 0.506, 0.494, 0.994)` | Pale warm Fujian rough-dressed granite ashlar blocks with subtle moss/ageing variation & crisp recessed mortar joints (`Gloss=48`) |
| `TERRACOTTA_ROOF` | `(1024, 0, 2048, 1024)` | `(0.506, 0.506, 0.994, 0.994)` | Warm Minnan orange-red cylindrical terracotta tiles with ridge shading & authentic kiln color variation (`Gloss=72`) |
| `GRANITE_TRIM` | `(0, 1024, 512, 1536)` | `(0.006, 0.256, 0.244, 0.494)` | Smooth pale dressed granite for classical columns, cornices, window sills, arch voussoirs, balustrades & stepped plinths (`Gloss=60`) |
| `CRIMSON_SHUTTER` | `(512, 1024, 1024, 1536)` | `(0.256, 0.256, 0.494, 0.494)` | Authentic dark jujube-crimson louvered wooden shutters & window frames (`02_北面全景.jpg`, `04_门廊斜视.jpg`, `Gloss=82`) |
| `AMBER_LOGGIA_WALL` | `(1024, 1024, 1536, 1536)` | `(0.506, 0.256, 0.744, 0.494)` | Recessed 1F/2F/3F portico inner granite wall & vaulted ceiling — daylight pale granite, **night `_Emissive` bathed in warm golden-amber glow** (`05_门廊夜间照明.jpg`!), SnowRemove `A=255` |
| `BRONZE_CANNON` | `(1536, 1024, 2048, 1536)` | `(0.756, 0.256, 0.994, 0.494)` | Aged oxidized dark bronze with subtle greenish-brown verdigris patina (`Metallic=215`, `Gloss=130`) |
| `PLAQUE_MUSEUM` | `(0, 1536, 1024, 1792)` | `(0.006, 0.131, 0.494, 0.244)` | Glossy jet-black plaque with crisp gold KaiTi calligraphy **`廈門大學人類博物館`** (`C:\Windows\Fonts\simkai.ttf`) + subtle night illumination in `_Emissive` |
| `LANTERN_AMBER` | `(0, 1792, 512, 2048)` | `(0.006, 0.006, 0.244, 0.119)` | Warm glowing hanging amber Chinese paper/glass lanterns (`_Emissive = (255, 190, 75)`), SnowRemove `A=255` |
| `LAMP_POST_WHITE` | `(512, 1792, 1024, 2048)` | `(0.256, 0.006, 0.494, 0.119)` | Heritage white painted iron lamp post (lower half) + glowing crisp warm-white lantern diffuser (upper half in `_Emissive`) |
| `SIDE_PLAQUES` | `(1024, 1536, 1536, 2048)` | `(0.506, 0.006, 0.744, 0.244)` | Commemorative dark wood/stone side plaques (`朱子学会` / `国学研究院`) & arched wrought-iron museum entrance surround |
| `FOYER_GLOW` | `(1536, 1536, 2048, 1792)` | `(0.756, 0.131, 0.994, 0.244)` | Illuminated museum lobby foyer behind central 1F arched glass doors & 2F arched fanlight (`_Emissive` warm-white museum gallery glow), SnowRemove `A=255` |
| `RIDGE_WHITE` | `(1536, 1792, 2048, 2048)` | `(0.756, 0.006, 0.994, 0.119)` | Crisp off-white lime-stuccoed Minnan roof ridges & classical gable pediment relief trim |

---

## 4. Mandatory Validation & QA Gate

1. **Texture Validator**: Run `py 06_Scripts/pack_cs2_textures.py --validate --name <Asset> --dir 04_ProjectFiles/<Asset>` for both `XMUScienceArtCenter` and `XMUAnthropologyMuseum` → MUST output `0 error(s)`.
2. **Mesh Integrity**:
   - Main LOD0: `< 60,000` verts, exactly `1` material named identically to `<AssetName>`.
   - `_Win.fbx` & `_Gls.fbx`: strictly `0` materials (`len(obj.data.materials) == 0`).
   - `_LOD1.fbx`: `< 50%` of LOD0 face count; `_LOD2.fbx`: `< 220` faces.
   - `settings.json`: Official `sharedAssets` mapping `_LOD1_*` and `_LOD2_*` to main 5 PNGs.
3. **Cycles Backface-Culled QA Renders** (`02_Blender_Models/P2B_ScienceArt_Museum/previews/`):
   - Daylight front/entrance, lakefront/rear, roof aerial oblique, LOD0/LOD1/LOD2 side-by-side comparison, AND night emissive showcase for BOTH buildings — every rendered PNG visually inspected via `read_file`.
