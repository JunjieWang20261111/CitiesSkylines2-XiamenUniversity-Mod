# Phase 5 — Upgrade 2 Specification: Songen / Jiageng 5-Hall Cluster & Furong Lake (`XMUSongenCluster` + `XMUSongenLake`)

## 1. Overview & CS2 Upgrade Architecture
Phase 5 Upgrade 2 (`U2_SongenJiageng`) delivers the architectural crown jewel of Xiamen University's Siming Campus — the iconic **21-story Songen Tower (颂恩楼 / 嘉庚三)** flanked symmetrically by the four **Jiageng Academic Wings (保欣丽英楼 / 成枫楼 / 祖营楼 / 钟铭选楼)**, linked by red-tile arched stone cloisters overlooking **Jiageng Ceremonial Plaza** and **Furong Lake (芙蓉湖)**.

Both assets are baked at **Campus World Origin `(0, 0, 0)`** using exact footprints from `CS2_Campus_Blueprint_v4.json` (`Blender (x, y, z) = (cs2_x, -cs2_z, height)`) and live-verified against `XMUCampusBase.fbx` via `BVHTree` so they attach to `XMUCampusBase` as fixed-slot modular campus upgrades with **0.00m alignment error** and **0 road/walkway overlaps**.

| Asset Folder (`04_ProjectFiles/`) | CS2 Role | Blueprint Items Covered | Origin |
| --- | --- | --- | --- |
| `XMUSongenCluster` | Fixed-Slot Building Upgrade (`_Win` night illumination) | `b-baoxinliying`, `b-chengfeng`, `b-songen`, `b-156122783`, `b-156122773` + 3 Arched Cloisters + Jiageng Ceremonial Plaza & Flagpole | `(0, 0, 0)` |
| `XMUSongenLake` | Fixed-Slot Water/Landscape Upgrade (`_Wtr` native water) | `w177695044` (Furong Lake 155-vert shoreline, Northern Peninsula, SE Circular Viewing Platform, West Curved Stepped Promenade, Twin Mid-Lake Boulders & Black Swans) | `(0, 0, 0)` |

---

## 2. Real-Photo Architectural Fidelity Mapping
Every proportion, color value, gable profile, roof curve, entrance canopy, plaque inscription, and waterfront element was derived directly from the curated reference photography under `01_Reference_Design/P5_U2_Photos/`:

### 2.1 `XMUSongenCluster` (5 Jiageng Hero Towers + Cloisters + Ceremonial Plaza)
1. **颂恩楼 / 嘉庚三 (`b-songen`, `cx=-64.80, cz=-36.40, rot=+13.0°, 34.0m × 30.1m, H=88.5m`)**
   - **3F Ashlar Granite Podium (`Z = 0.0..11.2m`)**: Rusticated cool-grey Fujian granite base piers & recessed teal windows (`_Win`), crowned by a continuous white cornice band.
   - **East (Lake-Facing) Monumental Maroon Portal (`03_正面`, `06_细节`)**: Deep burgundy-maroon split-brick portal framed by horizontal white stone courses on flanking piers, twin cylindrical grey granite columns, broad white granite segmental arch with keystone, **pale-mint translucent arched glass & steel spaceframe canopy**, gilded traditional Chinese calligraphy **`頌恩樓`** on the cream granite transom above, and the crisp white-and-XMU-blue bilingual entrance sign **`颂恩楼 / Song'en Building / 厦门大学`** (`05_细节`).
   - **West (Rear) Granite Portal (`04_背面`, `05_细节`)**: Stepped grey ashlar granite entry frame, recessed double-height lobby doors (`_Win`), wide arched teal curtain wall, and matching bilingual sign **`颂恩楼 / Song'en Building`**.
   - **14-Story Recessed Curtain-Wall Shaft (`Z = 11.2..60.2m`, `02_立面`, `08_斜视`)**: Applied identically across all 4 facades — solid pale cream-white granite corner piers with vertical punch windows & upper-floor concrete AC/sun-hoods flanking a deeply recessed central curtain-wall bay topped by a shallow segmental granite arch + keystone, crisp white vertical mullions framing a wider central teal-blue curtain glass spine (`_Win`).
   - **Stepped Pavilion Crown & 4 Corner Turrets (`Z = 60.2..71.2m`, `07_细节`, `08_斜视`)**: Four grey-ashlar corner pavilion turrets with circular oculus/porthole windows, clerestory ribbon bands, and warm terracotta-orange hipped mini-roofs; four grand central semicircular arched cathedral windows with white radial mullions & architraves flanked by 4 parapet bracket dentils on each wing.
   - **Observation Gallery & Double-Eave Swallowtail Roof (`Z = 71.2..88.5m`, `07_细节`)**: Recessed wrap-around teal glass observation gallery (`观景廊`, `_Win`) beneath a deep overhanging cantilevered eave with dougong-inspired corbel brackets, steep two-tier flared warm terracotta-orange glazed barrel-tile pyramidal roof with E/W skylight dormer slits, sweeping sculptural white **Minnan swallowtail ridge (`燕尾脊`)**, and slender central silver lightning spire (`Z = 88.5m`).

2. **Four 6-Story Jiageng Flanking Wings (`Z = 0.0..28.72m`, `02_嘉庚一与二`, `03_嘉庚四与五`, `04_嘉庚翼楼`, `05_嘉庚五`, `07_楼群`)**
   - `b-baoxinliying` (**保欣丽英楼 / 嘉庚一**, `cx=-21.5, cz=-124.1, 55.8m × 21.3m`, East & West gilded plaques **`保欣麗英樓`**)
   - `b-chengfeng` (**成枫楼 / 嘉庚二**, `cx=-39.3, cz=-81.6, 56.0m × 21.0m`, East & West gilded plaques **`成楓樓`**)
   - `b-156122783` (**祖营楼 / 嘉庚四**, `cx=-67.2, cz=+25.9, 54.1m × 17.1m`, East & West gilded plaques **`祖營樓`**)
   - `b-156122773` (**钟铭选楼 / 嘉庚五**, `cx=-69.4, cz=+72.6, 55.6m × 17.5m`, East & West gilded plaques **`鍾銘選樓`**)
   - Each wing features: 2-story scored grey granite arched colonnade podium; Floors 3–5 cream-white walls with rhythmic dark-framed teal windows (`_Win`); Floor 6 shallow segmental-arched windows with vertical white corbel pilasters; twin white vertical end corner piers flanking a recessed maroon-red brick bay with **3 curved bow-front white cantilevered balconies**, **grand 6F semicircular arched radial window (`_Win`)**, and iconic **3-tier stepped Minnan red-brick twin-peak split gable** with central notch & white coping; central projecting N/S vertical stair atriums with 4-story arched glass slots + 3 curved white sun-louvers + stepped split gables; intersecting warm terracotta-orange double-pitched corrugated tile roofs.

3. **Connecting Arched Cloisters, Ceremonial Plaza & Flagpole (`01_全景`, `03_正面`, `06_楼群`, `08_卫星`)**
   - **3 Continuous Single-Story Red-Tile Arched Stone Cloisters** (`1–2`, `2–3`, `3–4`): Scored grey granite square piers with molded capitals, semicircular white plaster arcades, and warm terracotta pitched tile roofs. The gap between `4` (祖营楼) and `5` (钟铭选楼) intentionally preserves full clearance for the active collector road in `XMUCampusBase.fbx`.
   - **Jiageng Ceremonial Granite Plaza (`Z = 0.220m` w/ `Z = 0.000m` vertical granite curb skirts)**: Live-clipped strictly `>= 1.35m` clear of Jiageng East Ave in `XMUCampusBase.fbx`, with broad 5-tier granite entrance steps, sculpted stone planter urns & manicured boxwood hedges, and the iconic **3-tier ceremonial flagpole monument** (`Z = 20.2m`) flying the crimson flag on Songen's East axis.

### 2.2 `XMUSongenLake` (Furong Lake `w177695044`)
- **Exact 155-Vertex Organic Shoreline (`173.3m × 148.8m`, `14,196 m²`)**:
  - Deep jade-slate submerged lakebed at `Z = 0.120m` (`> 0.10m` anti-Z-fighting floor).
  - Sloped Fujian granite seawall (`Z = 0.120..0.460m`), dressed granite coping (`0.00..+0.72m`, `Z = 0.460m`), and outer stone bank sloping cleanly to `Z = 0.000m` strictly within `+1.15m` (`< +1.5m` outer clearance limit vs `XMUCampusBase`'s Furong red-brick ring at `+2.8..+6.0m`).
  - Zero-material static water sheet `XMUSongenLake_Wtr.fbx` at `Z = 0.300m` (100% upward `+Z` normals), tucked `+0.22m` inside the solid granite coping block with local narrow-channel clamping across the 2.2m north peninsula channels so zero self-intersections or hairline cracks occur.
- **SE Iconic Circular Granite Viewing Platform (`01_卫星`, `03_航拍_圆形亲水平台.jpg`)**: Centered cleanly in the SE concave bay (`(165.5, -21.2), R = 7.2m, Z = 0.520m` deck w/ solid cylindrical skirt to `Z = 0.000m`, 1:1 radial Fujian granite fan paving + central terracotta-red 8-point compass rose medallion, perimeter stone bollards, `Z = 0.245m` shoreline landing apron, and 3 concentric semicircular granite amphitheater step tiers — strictly clear of `XMUCampusBase.fbx`).
- **West Curved Stepped Waterfront Promenade (`01_全景`, `02_航拍`)**: Nestled inside the West concave bay (`v[122..129]`, facing Songen Tower & Jiageng Plaza) with `Z = 0.245m` lower deck, `Z = 0.54m` upper terrace, granite waterfront bollards, and manicured hedge planters (`0` overlap vs `XMUCampusBase`'s Furong brick ring).
- **Northern Peninsula (`v[70..101]`)**: Gently domed lush emerald lawn (`Z = 0.46..0.92m` w/ `Z = 0.000m` skirts), sculpted tropical shrub mounds, central circular granite garden clearing (`R = 3.4m`), winding granite footpath, wooden/granite footbridge across the 3.7m north neck, and mossy shoreline granite boulders.
- **Iconic Mid-Lake Twin Granite Boulders & Black Swans (`05_全景`, `06_近景`)**: Weathered Fujian granite monolith (`6.8m × 3.5m × 2.35m` tall) + companion boulder (`2.5m × 1.9m × 1.18m`) grounded on the `Z = 0.120m` basin floor at `(52.0, -24.0)` & `(46.2, -26.5)`, accompanied by a graceful pair of XMU Black Swans (`黑天鹅`) and South Cove green rockery bank.

---

## 3. Exact Mesh, LOD, Texture & Clearance Metrics

### 3.1 `XMUSongenCluster`
| Sub-Asset / Metric | Verts | Faces | Materials | NaN / N-gons / Degen | `low_horiz(<0.10m)` | Bounds (Blender m) | File Size |
| --- | ---: | ---: | --- | --- | ---: | --- | ---: |
| `XMUSongenCluster.fbx` (LOD0) | **16,705** (< 42k) | **10,390** | `1` (`XMUSongenCluster`) | `0 / 0 / 0` | **0** | `X[-101.31, +10.51] Y[-88.08, +141.07] Z[0.00, 88.50]` | 851,932 B |
| `XMUSongenCluster_Win.fbx` | **2,420** | **963** | **`0`** (native CS2 glass) | `0 / 0 / 0` | **0** | `X[-97.01, +6.31] Y[-86.99, +140.01] Z[0.40, 74.20]` | 58,236 B |
| `XMUSongenCluster_LOD1.fbx` | **5,375** | **3,158** (**30.4%** < 48%) | `1` (`XMUSongenCluster`) | `0 / 0 / 0` | **0** | `X[-101.31, +10.51] Y[-88.08, +141.07] Z[0.00, 88.50]` | 247,676 B |
| `XMUSongenCluster_LOD2.fbx` | **360** | **234** (< 1,500) | `1` (`XMUSongenCluster`) | `0 / 0 / 0` | **0** | `X[-98.41, +8.01] Y[-87.68, +140.67] Z[0.00, 88.50]` | 37,676 B |

- **Textures (`2048×2048` uniform 5-map PBR)**: `_BaseColor` (RGBA), `_Normal` (RGB OpenGL +Y), `_MaskMap` (RGBA, `B_max = 0`), `_ControlMask` (RGBA), `_Emissive` (RGB, **`max = 0` pure black**).
- **`settings.json`**: `10` `sharedAssets` entries mapping `_LOD1_*` & `_LOD2_*` to the 5 main PNGs.
- **`pack_cs2_textures.py --validate`**: **`0 error(s)`**.
- **Live `XMUCampusBase.fbx` `BVHTree` Overlap Audit**: **`0` ground overlaps**.

### 3.2 `XMUSongenLake`
| Sub-Asset / Metric | Verts | Faces | Materials | NaN / N-gons / Degen | `low_horiz(<0.10m)` / `down_horiz` | Bounds (Blender m) | File Size |
| --- | ---: | ---: | --- | --- | --- | --- | ---: |
| `XMUSongenLake.fbx` (LOD0) | **2,032** (< 42k) | **1,855** | `1` (`XMUSongenLake`) | `0 / 0 / 0` | **`0 / 0`** | `X[+3.15, +175.86] Y[-68.45, +68.72] Z[0.00, 2.47]` | 192,924 B |
| `XMUSongenLake_Wtr.fbx` | **155** | **153** | **`0`** (native CS2 water, 100% `+Z`) | `0 / 0 / 0` | **`0 / 0`** | `Z = 0.300m` (tucked `+0.22m` into coping) | 14,796 B |
| `XMUSongenLake_LOD1.fbx` | **952** | **833** (**44.9%** < 48%) | `1` (`XMUSongenLake`) | `0 / 0 / 0` | **`0 / 0`** | `X[+3.15, +175.85] Y[-68.45, +68.72] Z[0.00, 2.47]` | 101,324 B |
| `XMUSongenLake_LOD2.fbx` | **218** | **210** (< 1,500) | `1` (`XMUSongenLake`) | `0 / 0 / 0` | **`0 / 0`** | `X[+3.76, +175.43] Y[-67.96, +66.92] Z[0.00, 2.47]` | 41,372 B |

- **Textures (`2048×2048` uniform 5-map PBR)**: `_BaseColor` (RGBA), `_Normal` (RGB OpenGL +Y), `_MaskMap` (RGBA, `B_max = 0`), `_ControlMask` (RGBA), `_Emissive` (RGB, **`max = 0` pure black**).
- **`settings.json`**: `10` `sharedAssets` entries mapping `_LOD1_*` & `_LOD2_*` to the 5 main PNGs.
- **`pack_cs2_textures.py --validate`**: **`0 error(s)`**.
- **Live `XMUCampusBase.fbx` `BVHTree` Overlap Audit**: **`0` ground overlaps**.

---

## 4. Backface-Culled Cycles QA Verification
All 5 Cycles QA previews in `02_Blender_Models/P5_U2_Songen/previews/` were rendered with single-sided backface culling (`ShaderNodeNewGeometry.Backfacing -> Transparent BSDF`) and visually inspected:
1. `p5_u2_01_east_across_furong_lake.png`: Classic East-to-West postcard panorama across Furong Lake showing Songen Tower, all 4 Jiageng wings, red-tile arched cloisters, Jiageng Plaza & flagpole, mid-lake twin boulders, black swans & northern peninsula.
2. `p5_u2_02_songen_crown_plaque_closeup.png`: Dual-panel macro closeup verifying Songen's steep terracotta double-eave crown, sweeping white swallowtail ridge, corbel brackets, 4 corner turrets & radial cathedral arch (left), plus the East maroon portal, pale-mint arched glass spaceframe canopy, gilded `頌恩樓` calligraphy, and crisp `颂恩楼 / Song'en Building / 厦门大学` bilingual plaque (right).
3. `p5_u2_03_jiageng_wings_west_plaza.png`: Elevated West/Southwest oblique verifying all 5 buildings' West & South facades, stepped red-brick split gables, curved white balconies, gilded plaques (`保欣麗英樓`, `成楓樓`, `祖營樓`, `鍾銘選樓`), central glass stair atriums & arched granite colonnades.
4. `p5_u2_04_furong_lake_aerial_detail.png`: Full Furong Lake aerial verifying the 155-vert granite coping shoreline, SE Circular Granite Viewing Platform w/ terracotta compass rose medallion & semicircular amphitheater steps, Northern Peninsula garden hub/footpath/footbridge, South Cove rockery, mid-lake boulders & West curved stepped promenade.
5. `p5_u2_05_topdown_campus_overlay.png`: True orthographic top-down alignment overlay with `XMUCampusBase.fbx` proving 0.00m campus origin alignment and zero overlap with Jiageng West/East avenues, the southern collector road, or the outer Furong Lake red-brick walkway ring.

---

## 5. Bilingual Localization Snippets (`en-US` & `zh-HANS`)
*(Ready for integration into `05_UI_Localization/Localization_en-US.json` and `Localization_zh-HANS.json` during the final release pass.)*

### `en-US`
```json
{
  "Assets.NAME[XMUSongenCluster]": "Xiamen University - Songen Tower & Jiageng Five-Hall Cluster",
  "Assets.DESCRIPTION[XMUSongenCluster]": "The architectural centerpiece of Xiamen University's Siming Campus, uniting the 21-story Songen Tower (Jiageng III) and its four symmetrical flanking Jiageng academic wings (Baoxin Liying, Chengfeng, Zuying, and Zhong Mingxuan Halls). Linked by terracotta-roofed arched granite cloisters fronting Jiageng Ceremonial Plaza and flagpole monument, the cluster blends pale Fujian granite facades, stepped red-brick split gables, and Songen's double-eave terracotta swallowtail crown. Attaches to XMUCampusBase at (0, 0, 0).",
  "Assets.NAME[XMUSongenLake]": "Xiamen University - Furong Lake & Waterfront Promenade",
  "Assets.DESCRIPTION[XMUSongenLake]": "Xiamen University's beloved heart at the foot of Songen Tower, recreating Furong Lake's organic 155-point shoreline, deep jade-slate basin, Fujian granite seawalls, landscaped northern peninsula with garden paths and wooden footbridge, curved Songen waterfront terrace, iconic southeast circular granite viewing platform with terracotta compass medallion and amphitheater steps, and signature mid-lake weathered boulders with gliding black swans. Attaches to XMUCampusBase at (0, 0, 0)."
}
```

### `zh-HANS`
```json
{
  "Assets.NAME[XMUSongenCluster]": "厦门大学 · 嘉庚楼群（颂恩楼与五楼联排）",
  "Assets.DESCRIPTION[XMUSongenCluster]": "厦门大学思明校区的地标建筑核心，以21层主楼颂恩楼（嘉庚三）为中轴，对称翼展保欣丽英楼（嘉庚一）、成枫楼（嘉庚二）、祖营楼（嘉庚四）与钟铭选楼（嘉庚五）。五座嘉庚风格建筑由红瓦白拱石柱连廊串联，面向嘉庚广场宽阔台阶与升旗台，融合闽南花岗岩立面、阶梯式红砖双峰山墙、弧形挑阳台与重檐燕尾脊红瓦塔冠。可于校园原点 (0, 0, 0) 无缝挂载至 XMUCampusBase。",
  "Assets.NAME[XMUSongenLake]": "厦门大学 · 芙蓉湖与亲水景观带",
  "Assets.DESCRIPTION[XMUSongenLake]": "镶嵌于嘉庚楼群东畔的厦门大学标志性湖景，按真实155点有机岸线还原芙蓉湖深翠石砌湖盆、花岗岩护岸压顶、湖心景观巨石与黑天鹅、北部景观半岛（草坪、花岗岩园路与木质拱桥）、嘉庚广场临湖弧形亲水台阶，以及东南岸标志性圆形亲水观景平台与半圆形阶梯看台。可于校园原点 (0, 0, 0) 无缝挂载至 XMUCampusBase。"
}
```

---

## 6. Reproducible Asset Pipeline Commands
```powershell
# 1. Generate 2K 5-map CS2 PBR atlases for BOTH XMUSongenCluster and XMUSongenLake
py "06_Scripts\generate_p5_u2_songen_textures.py"

# 2. Build origin-(0,0,0) meshes, LODs, _Win/_Wtr, audit clearances, export FBXs & render 5 QA PNGs
& "E:\Blender\blender.exe" --background --python "06_Scripts\build_p5_u2_songen.py"

# 3. Validate both CS2 export folders (0 error(s))
py "06_Scripts\pack_cs2_textures.py" --validate --name XMUSongenCluster --dir "04_ProjectFiles\XMUSongenCluster"
py "06_Scripts\pack_cs2_textures.py" --validate --name XMUSongenLake --dir "04_ProjectFiles\XMUSongenLake"
```
