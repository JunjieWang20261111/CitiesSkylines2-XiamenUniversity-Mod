# 厦门大学校园建筑模组 | Xiamen University Campus Asset Pack (Cities: Skylines II)

> 一套 100% 原创的《城市：天际线 2》（Cities: Skylines II）模块化中国高校教育建筑资产模组，以**嘉庚建筑风格**还原厦门大学思明校区标志性建筑群。

## 建筑内容与开发进度（Roadmap）

采用 CS2 官方 **主建筑（Building Prefab）+ 附着扩展（Building Extension）+ 独立子建筑升级（Sub-Building）** 架构，数值对标原版 University 平衡性：

- [x] **M1（核心主楼 / MVP · `v0.1.0-m1` 已实机验收通过）**：**群贤楼**（`XMUQunxianHall`）+ 独立自定义 Prop **陈嘉庚铜像及圆形花坛**（`XMUTanKahKeeStatue`）— `12×12` 格紧凑型综合性大学（容量 1,000 / 造价 ₡800,000 / 月维护 ₡55,000），含 `_Win` 视差窗、完整 LOD1/LOD2 贴图共享、自定义矢量图标与中英双语本地化（详见 [M1 发布说明](./07_Build_Releases/M1_v0.1.0/RELEASE_NOTES.md)）
- [ ] **M2（附着扩展升级）**：**老“大南校门”**（`XMUOldSouthGate`）— 附着于群贤楼正前方预留槽位
- [ ] **M3（独立子建筑升级）**：**演武场**（`XMUYanwuField`）— 标准蓝色跑道田径场与特色看台
- [ ] **M4（独立子建筑升级）**：**建南大会堂**（`XMUJiannanAuditorium`）— 爱奥尼柱廊与宏伟重檐歇山顶礼堂
- [ ] **M5（独立子建筑升级）**：**颂恩楼**（`XMUSongenBuilding`）— 21 层嘉庚主楼，大幅扩展招生容量
- [ ] **M6（独立子建筑升级）**：**厦门世茂海峡大厦（世茂双子塔）**（`XMUShimaoTwinTowers`）— 300 米双风帆海滨地标

## M1 渲染预览

| 群贤楼正面与陈嘉庚铜像广场 | 群贤楼高空两翼单面剔除核验 | 陈嘉庚铜像及花坛特写 |
| :---: | :---: | :---: |
| ![Qunxian Hall Front](./02_Blender_Models/M1_QunxianHall/previews/preview_01_front_plaza.png) | ![Qunxian Hall Wing Aerial](./02_Blender_Models/M1_QunxianHall/previews/preview_06_wing_aerial.png) | ![Tan Kah Kee Statue](./02_Blender_Models/M1_QunxianHall/previews/preview_04_statue_closeup.png) |

## 从源码复现 M1 资产

```powershell
# 1. 生成群贤楼 2K CS2 PBR 5 贴图与精模 + _Win 视差窗
python 06_Scripts/generate_m1_qunxian_textures.py
blender --background --python 06_Scripts/build_m1_qunxian_detailed.py

# 2. 生成陈嘉庚铜像雕塑、Cycles AO 烘焙与 2K PBR 贴图
blender --background --python 06_Scripts/build_m1_tankahkee_statue.py

# 3. 生成 LOD1 / LOD2 远景模型、settings.json 贴图共享与单面剔除 QA 核验图
blender --background --python 06_Scripts/build_m1_lods.py

# 4. 校验 CS2 官方资产目录规范
python 06_Scripts/pack_cs2_textures.py --validate --name XMUQunxianHall --dir 04_ProjectFiles/XMUQunxianHall
python 06_Scripts/pack_cs2_textures.py --validate --name XMUTanKahKeeStatue --dir 04_ProjectFiles/XMUTanKahKeeStatue
```

资产编辑器组装与 `.cok` 打包完整步骤见 [M1_CS2_Editor_Assembly_Guide.md](./01_Reference_Design/M1_CS2_Editor_Assembly_Guide.md)。

## 目录结构

```text
XMU/
├── XMU_Mod_Master_Plan.md       # 完整任务规划与里程碑总表 (v3.0)
├── 01_Reference_Design/         # 测绘规格书、尺寸表与参考图
├── 02_Blender_Models/           # Blender 5.3 原创 3D 工程（白模/精模/LOD）
├── 03_Texture_Sources/          # ArmorPaint / Photoshop 原创 PBR 贴图工程
├── 04_ProjectFiles/             # 符合 CS2 官方 Asset Importer 规范的纯英文导入目录
├── 05_UI_Localization/          # SVG 菜单图标、Paradox Mods 宣传图、中英文本地化
├── 06_Scripts/                  # Blender 辅助生成/质检脚本、CS2 PBR 贴图打包脚本
└── 07_Build_Releases/           # 正式打包的 .cok 文件与实机验收记录
```

## 开发工具链
- **Cities: Skylines II** (`v1.7.0f1` 官方 Asset Editor & Asset Importer) + **Skyve**
- **Blender 5.3.1** · **ArmorPaint** · **Adobe Photoshop 2026** · **Inkscape 1.4.4** · **PureRef** · **Python 3.14**

## 开源许可（License）
本项目全部文档、脚本与原创资产均采用宽松的 **MIT License** 开源（详见 [LICENSE](./LICENSE)）。
