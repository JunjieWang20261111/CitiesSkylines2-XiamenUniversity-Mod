# Phase 2A — Qunxian Heritage Cluster Wings Specification (1921 Jiageng Historic Buildings)

> **Scope**: Lane 2A — 4 National Key Heritage 1921 Jiageng buildings flanking M1 `XMUQunxianHall` to form the iconic 5-building **Qunxian Heritage Cluster** (`囊萤楼 — 同安楼 — 群贤楼 — 集美楼 — 映雪楼`).
> **Coordinate Standard**: Blender `1u = 1m`, main building ground center at `(0, 0, 0)`, bottom `Z = 0`, primary South facade facing `-Y` (exports to CS2 `+Z`).
> **Color Harmony**: Dressed pale Fujian granite ashlar, crimson louvered wooden shutters, and emerald-green glazed sanchuan swallowtail roofs calibrated pixel-for-pixel against verified M1 `XMUQunxianHall`.

---

## 1. Master Dimension & Placement Table (Locked to `CS2_Campus_Blueprint_v4.json`)

| Asset Name (CS2) | Chinese Name | Blueprint ID | Main Body Footprint (`W × D`) | Total Span w/ Corridor Stubs | Peak Height (`H`) | Floors | Current Roof Palette (Locked) | Corridor Linking Stubs |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **`XMUNangyingHall`** | 囊萤楼 | `b-156122793` | `50.4m × 18.4m` | `54.2m × 18.4m` | `~14.8m` | 3F | Warm orange-red terracotta cross-gable (`双坡红瓦`) | East (`+X`) `3.8m` emerald-green tiled corridor |
| **`XMUTonganHall`** | 同安楼 | `b-tongan` | `54.3m × 13.5m` | `62.3m × 13.5m` | `~14.3m` | 2F | Emerald-green glazed Sanchuan Xieshan (`翠绿琉璃瓦三川燕尾歇山顶`) | West (`-X`) & East (`+X`) `4.0m` emerald-green tiled corridors |
| **`XMUJimeiHall`** | 集美楼 | `b-jimei` | `53.5m × 13.5m` | `61.5m × 13.5m` | `~14.3m` | 2F | Emerald-green glazed Sanchuan Xieshan (`翠绿琉璃瓦三川燕尾歇山顶`) | West (`-X`) & East (`+X`) `4.0m` emerald-green tiled corridors |
| **`XMUYingxueHall`** | 映雪楼 | `b-156122775` | `50.1m × 17.1m` | `53.9m × 17.1m` | `~14.8m` | 3F | Warm orange-red terracotta cross-gable (`双坡红瓦`) | West (`-X`) `3.8m` emerald-green tiled corridor |

> **Blueprint Alignment Note**: Every asset keeps its **main building body strictly centered at `(0, 0, 0)`** so automated Phase 3 placement at `(cs2_x, cs2_z, rot_y_deg)` lands dead-on the real footprint. Inter-building edge gaps in `CS2_Campus_Blueprint_v4.json` are `15.15m–16.59m`, so `3.8m + 4.0m = 7.8m` corridor stubs never collide while framing authentic covered approaches.

---

## 2. Architectural Fidelity Checklist (Calibrated Against Measured Drawings & 2024 Photos)

### 2.1 Outer Twin Pair: `XMUNangyingHall` (囊萤楼) & `XMUYingxueHall` (映雪楼)
Calibrated directly against `01_NangyingHall/` (`02`, `04`, `05`, `07`, `09`, `10`) and `04_YingxueHall/` (`03`, `06`, `07`, `08`, `70_图纸_正立面.jpg`, `71_图纸_双侧立面.jpg`, `72_图纸_屋顶平面.jpg`):
- **Plan & 3F Recessed U-Shaped Terrace**:
  - 1F & 2F occupy full rectangular footprint (`50.4m × 18.4m` / `50.1m × 17.1m`) with twin end corner towers (`8.6m` wide each) articulating `0.25m` proud on South/North.
  - 3F features an expansive recessed **U-shaped open terrace** paved in warm terracotta square tiles (`红方砖露台`), bounded along the South edge by a continuous **white granite slotted stone balustrade** divided into 9 bays by square piers.
  - Behind the open terrace sits a recessed **covered 3F verandah colonnade** supported by **8 classical round white granite columns** (`3 West + 2 Central Pavilion + 3 East`) with Tuscan bases and capitals, shaded crimson ceiling (`SnowRemove = 255`), and warm night lighting.
- **Central Pavilion & Stepped Minnan-Baroque Gables (`中亭与山花`)**:
  - At center (`X = 0`), a `4.4m`-wide cross-gable pavilion projects `~2.2m` forward into the 3F terrace on 2 front classical columns, crowned by a **stepped curved-shoulder Minnan-Baroque granite gable** with molded coping and corner vase finials (`宝瓶柱头`).
  - **Tailored Carved Stone Tablets (Traditional Right-to-Left Gold KaiTi on Dark Granite)**:
    - `XMUNangyingHall`: **`螢 囊`** (`民國十一年` right, `陳敬賢書` left).
    - `XMUYingxueHall`: **`雪 映`** (`民國十年` right, `陳嘉庚書` left).
- **South Facade Rhythm (13 Total Bays = `2 West Wing + 9 Central + 2 East Wing`)**:
  - **1F**: Central recessed **semi-circular granite arched portal** inside rectangular molded stone surround (`X = 0`), flanked by 4 tall crimson shutter windows on each side + 2 tall windows on each corner wing.
  - **2F**: 13 uniform tall crimson louvered shutter windows topped by a projecting continuous granite stringcourse cornice.
- **CRITICAL AUTHENTIC DIFFERENCE BETWEEN NANGYING & YINGXUE** (verified in `04_YingxueHall/07_两翼山墙对照.jpg` & `70_图纸_正立面.jpg`):
  - **`XMUNangyingHall`**: Twin corner-tower 3F stepped gables (South & North) AND North central stepped gable feature **Gothic pointed-arch upper windows (`尖拱窗`)** with arched granite surrounds and pointed-arch crimson mullions + `_Win` glass!
  - **`XMUYingxueHall`**: Twin corner-tower 3F stepped gables (South & North) AND North central gable feature **classical rectangular upper windows (`方窗`)** with crimson multi-pane frames/shutters + `_Win` glass!
- **North Rear & East/West Side Elevations**:
  - North rear: Twin corner gables + central narrow stepped gable (with triangular pedimented 2F doorway + mini iron rail, 1F rear door, 3F window) + `4 + 4` central bays (tall 1F/2F windows, compact 3F windows).
  - East & West side walls (`71_图纸_双侧立面.jpg`): Centered 1F **semi-circular arched doorway**, 1 centered 2F tall window, 4 compact evenly-spaced 3F windows.
- **Roof Geometry (`72_图纸_屋顶平面.jpg`)**:
  - Warm orange-red terracotta double-slope Western pantile roofs (`双坡红瓦`): North-South ridges over both full-depth end wings, East-West ridge over the recessed North central 3F block, and short North-South cross-gable ridge over the central 3F pavilion!

### 2.2 Inner Twin Pair: `XMUTonganHall` (同安楼) & `XMUJimeiHall` (集美楼)
Calibrated directly against `02_TonganHall/` (`02`, `04`, `05`, `06`, `07`, `08`, `70_图纸_正立面.jpg`) and `03_JimeiHall/` (`01`, `02`, `04`, `05`, `70_图纸_正立面.jpg`, `71_图纸_背立面.jpg`):
- **South Facade Rhythm (`1 + 9 + 1 = 11` Ground Arches, `1 + 9 + 1` Upper Bays)**:
  - **1F (`Z = 0.0–4.35m`)**: Recessed `2.6m`-deep shaded verandah corridor behind **9 continuous central semi-circular granite arches** (with molded archivolts & keystones) + **2 flanking end arches** inside the `6.2m` outer corner bays. Central arch opens onto deep crimson double doors / vestibule.
  - **2F (`Z = 5.25–8.45m`)**:
    - Central colonnade: **9 open bays** framed by **10 rusticated square granite piers**, with **EXACTLY ONE slender classical round white granite column** centered inside each bay (matching `70_图纸_正立面.jpg`, `04_革命史展览馆入口.webp`, `02_鲁迅纪念馆正面.png`).
    - Outer West & East solid corner bays: **tripartite crimson louvered shutter windows** (narrow + wide center + narrow).
    - Projecting **crimson wooden rafter tails (`朱红挑梁`)** under deep eaves.
- **Tailored Entrance Plaques (Centered on 1F–2F Granite Spandrel Above Central Arch)**:
  - `XMUTonganHall`: Horizontal dark slate-black plaque with gold calligraphy **`厦门大学革命史展览馆`** + small **`同安楼`** building sign below.
  - `XMUJimeiHall`: Iconic matte-black lacquer plaque with gold calligraphy **`魯迅紀念館`** (`郭沫若` vertical signature on right) + small **`集美楼`** building sign below.
- **North Rear & Side End Elevations (`71_图纸_背立面.jpg`, `02_TonganHall/05_西端斜面与连廊.jpg`)**:
  - North rear: Symmetrical 13-bay granite wall with central 1F door + 2F French door featuring **cantilevered wrought-iron mini-balcony** & **triangular stone pediment**, flanked by `6 + 6` crimson shuttered windows on both 1F and 2F.
  - West & East gable ends: 3 upper crimson shutter windows + ground-level side archway opening seamlessly beneath the **emerald-green-tiled covered linking corridors** (`4.0m` stub on both West and East ends).
- **Emerald-Green Glazed Sanchuan Swallowtail Roof (`翠绿琉璃瓦三川燕尾歇山顶`)**:
  - Concave Minnan Xieshan roof (`反宇举折`) with raised central sanchuan ridge section, **4 sweeping curved swallowtail horns**, **2 transverse roof divider ridges (`分水垂脊`)** with upturned eave scrolls, **blue-white key-fret ceramic ridge frieze (`蓝白回纹剪瓷雕`)**, **crimson gable triangles (`朱红山花`)** with blue-white cloud pendants (`悬鱼`), **golden-ochre drip-tile eave border**, and **4 polychrome corner dragon scrolls (`戗脊卷`)**.

---

## 3. Shared 2048×2048 CS2 5-Map PBR Trim-Atlas Layout

All 4 assets share an identical UV region layout (`06_Scripts/generate_p2a_qunxian_wings_textures.py`) while baking each building's authentic custom plaque into Region 7:

| Region Key | UV Rect `(u0, v0, u1, v1)` | Material & Purpose | MaskMap / ControlMask / Emissive |
| :--- | :--- | :--- | :--- |
| `GRANITE_WALL` | `(0.006, 0.506, 0.494, 0.994)` | Pale Fujian dressed granite ashlar (M1 matched) | Matte stone gloss `48`, Snow allowed |
| `ROOF_RED_TILE` | `(0.506, 0.756, 0.994, 0.994)` | Warm orange-red Western terracotta pantiles (Nangying/Yingxue) | Ceramic gloss `88`, coat `25` |
| `ROOF_EMERALD_CENTER` | `(0.506, 0.506, 0.994, 0.744)` | Emerald-green barrel + warm terracotta pan tiles + ochre drip eave | Glazed coat `145`, gloss `158` |
| `GRANITE_TRIM` | `(0.006, 0.256, 0.244, 0.494)` | Smooth dressed pale granite columns, moldings, arches, balustrades | Gloss `68` |
| `CRIMSON_TIMBER` | `(0.256, 0.256, 0.369, 0.494)` | Vermilion/jujube crimson beams, window frames, Xieshan gable fill | Gloss `88`, `SnowRemove = 255` |
| `CRIMSON_SHUTTER` | `(0.381, 0.256, 0.494, 0.494)` | Deep crimson wooden louvered shutters with recessed slat normal | Gloss `92`, `SnowRemove = 255` |
| `ROOF_EMERALD_WING` | `(0.506, 0.256, 0.994, 0.494)` | Lush jade-emerald glazed cylindrical roof & corridor tiles + ochre eave | Glazed coat `155`, gloss `165` |
| `RIDGE_TRIM` | `(0.006, 0.131, 0.244, 0.244)` | Blue-white key-fret ceramic ridge frieze + gold/vermilion base | Glazed coat `135`, gloss `150` |
| `DRAGON_SCROLL` | `(0.256, 0.131, 0.494, 0.244)` | Polychrome Jiageng corner dragon scroll ceramic (`戗脊卷`) | Glazed coat `135`, gloss `150` |
| `GABLE_PENDANT` | `(0.006, 0.006, 0.244, 0.119)` | Crimson gable + vivid blue-white painted cloud pendant (`悬鱼`) | Coat `120`, gloss `140` |
| `DARK_IRON` | `(0.256, 0.006, 0.494, 0.119)` | Wrought-iron railings & dark recessed door/window backings | Metallic `190`, gloss `128`, `SnowRemove = 255` |
| `PLAQUE_MAIN` | `(0.506, 0.131, 0.744, 0.244)` | **Per-building custom high-res inscribed plaque** (crisp gold `(242, 206, 102)` on deep dark slate/lacquer) | Pure black `_Emissive` (zero HDR bloom), `SnowRemove = 255` |
| `PLAQUE_SUB` | `(0.506, 0.006, 0.744, 0.119)` | Secondary building heritage sign (`同安楼`/`集美楼`) or decorative stone cartouche | Pure black `_Emissive`, `SnowRemove = 255` |
| `TERRACOTTA_DECK` | `(0.756, 0.131, 0.994, 0.244)` | Warm square terracotta paving tiles (Nangying/Yingxue 3F terrace) | Gloss `66` |
| `SHADED_ARCADE` | `(0.756, 0.006, 0.994, 0.119)` | Shaded verandah walls & ceilings | `SnowRemove = 255`, pure black `_Emissive` (daylight-safe; night lighting via `_Win.fbx`!) |

---

## 4. CS2 Pipeline Deliverables & Verification Targets

For **every** asset in `{XMUNangyingHall, XMUTonganHall, XMUJimeiHall, XMUYingxueHall}`:
1. `04_ProjectFiles/<Asset>/<Asset>.fbx` — LOD0 (`1` material named `<Asset>`, `< 60,000` verts, analytical outward normals, `[0..1]` UVs, `FBX_SCALE_NONE`).
2. `04_ProjectFiles/<Asset>/<Asset>_Win.fbx` — Parallax window sub-mesh (`0` materials!).
3. `04_ProjectFiles/<Asset>/<Asset>_LOD1.fbx` — Clean mid-distance mesh (`< 50%` LOD0 faces, `1` material named `<Asset>_LOD1`).
4. `04_ProjectFiles/<Asset>/<Asset>_LOD2.fbx` — Crisp distant silhouette (`< 200` faces, `1` material named `<Asset>_LOD2`).
5. `04_ProjectFiles/<Asset>/settings.json` — Official CS2 `sharedAssets` texture sharing for `_LOD1` & `_LOD2`.
6. Five 2048×2048 CS2 PBR PNGs passing `py 06_Scripts/pack_cs2_textures.py --validate` with **0 error(s)**.
7. Backface-culled Cycles QA renders in `02_Blender_Models/P2A_QunxianWings/previews/` visually inspected via `read_file`.
