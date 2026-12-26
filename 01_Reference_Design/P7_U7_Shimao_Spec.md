# U7 · 厦门世茂海峡大厦双子塔 / XMUShimaoTwinTowers

## 挂载与尺度

按 HANDOFF v4.2 作为校外自由摆放的 `Sub-Building`。资产内部名为 `XMUShimaoTwinTowers`，建造费 ₡2,800,000，月维护费 ₡65,000，学生容量增量 0。由总装阶段配置商业地价与滨海地标效果。

| 项目 | 模型尺寸或定位（米） |
| --- | --- |
| 原点 | 自身占地中心地面 (0, 0, 0)，所有网格同源，单位缩放，未加校园偏移 |
| 朝向 | 海侧主立面朝 Blender −Y，城市侧朝 +Y，Z 向上 |
| 各级主模型包围盒 | X −80 至 +80，Y −56 至 +56，Z 0 至 300，占地 160 × 112，即 20 × 14 格 |
| 塔身 | 基部轴心 (−41, 0)、(+41, 0)，相距 82。两塔平面各偏转 7°，双弧截面约 62 × 49.4 |
| 玻璃墙顶与最高点 | 康莱德侧 275 / 298，世茂侧 277 / 300，含钢架及维护吊臂 |
| 商业裙楼 | 墙体长约 136，进深约 77，主屋面 24，机房与天窗另计 |
| 广场 | 石板与深色分缝为同一平面相邻网格，Z = 0.230，四周立缘直落 Z = 0 |

尺寸取自导出模型。依据 [实景图目录](P7_U6U7_Photos/04_ShimaoTwinTowers/) 的 01–03 判断双帆剪影，04–05 区分海侧横向楼层带和城市侧渐宽竖肋，06–07 构造开敞斜撑钢架、屋面机房和维护吊臂，08–10 对照白色弧墙、金色店招、广告屏、沿街玻璃雨篷，11–12 用于夜窗分布。结合 20 × 14 格上限压缩裙楼，塔距、曲线、幕墙分格及广场小品为照片估构。模型的 64 道幕墙分层用于贴图采样，未据此推算实际楼层。

## 重建与输出

在仓库根目录运行下列命令。需要本机 Python、Pillow、NumPy、Windows 的微软雅黑与 Arial 粗体，以及 E 盘的 Blender 5.3.1。

```powershell
py -B 06_Scripts/generate_p7_u7_textures.py --build
```

单独重建贴图时移除 `--build`。若只需在贴图生成后重新建模或校验，可分别执行以下命令。

```powershell
& E:/Blender/blender.exe -b -t 4 --factory-startup --python-exit-code 1 -P 06_Scripts/build_p7_u7_shimao.py
py -B 06_Scripts/pack_cs2_textures.py --validate --name XMUShimaoTwinTowers --dir 04_ProjectFiles/XMUShimaoTwinTowers
```

- [贴图源](../03_Texture_Sources/P7_U7_Shimao/) 含 16 位高度场 `Relief.png` 和图集像素矩形 `Atlas.json`。随机数固定种子，商场海报为程序化图案。
- [模型](../02_Blender_Models/P7_U7_Shimao/XMUShimaoTwinTowers.blend) 内含五个对象和打包贴图。默认只显示主网格，特殊网格和 LOD 可从大纲视图单独开启。
- [导入目录](../04_ProjectFiles/XMUShimaoTwinTowers/) 含 5 个 FBX、5 张 2048 × 2048 PNG 和 `settings.json`，两级 LOD 共 10 条 `sharedAssets`。导出使用公制 1:1、`FBX_SCALE_NONE`、前向 −Z、上向 Y 和烘焙轴变换。

## 单包验收

以下为 [MeshAudit.json](../02_Blender_Models/P7_U7_Shimao/MeshAudit.json) 的自动核查结果。裂点估算按顶点、法线和 UV 去重，未在 Unity 中计数。面角总数为每个面角均拆开的保守上限。

| 网格 | 顶点 | 裂点估算 | 面角 | 面 | 三角形 | 材质数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 主模型 | 18,505 | 36,055 | 48,412 | 12,131 | 24,150 | 1 |
| LOD1 | 2,119 | 3,746 | 6,104 | 1,547 | 3,010 | 1 |
| LOD2 | 159 | 302 | 538 | 141 | 256 | 1 |
| Gls | 4,344 | 4,520 | 16,744 | 4,186 | 8,372 | 0 |
| Win | 18,880 | 18,880 | 18,880 | 4,720 | 9,440 | 0 |

主网格低于 38,000 顶点，无需拆分。LOD1 面数约为主网格的 12.75%，保留双弧塔身和简化钢架。LOD2 保留双帆、裙楼、吊臂及广场。塔冠缓斜梁以 V 形折底收口，雨篷与门头的横梁采用三棱截面。

五个 FBX 均已回导 Blender 核对原点、包围盒、顶点、面数及材质槽。三角化后按 `abs(normal.z) > 0.7` 复核，五个网格均满足 `low_horiz(<0.10m) = 0`、`down_horiz = 0`，该范围内所有顶点均达到 0.12 m。主网格与 LOD1 的最小法线 Z 分量分别为 −0.67153、−0.64006。

主模型与两级 LOD 均仅使用同名材质。银肋基色 (211,216,224)，玻璃底色 (73,106,126)。BaseColor 为 RGBA 不透明，Normal 为 RGB OpenGL +Y 高度场法线，MaskMap 为金属度、清漆、零、光泽度，ControlMask 的 RGB 全零，A 为除雪遮罩。实测 `emis_max = 0`，`mask_B_max = 0`。商场深色屏保持熄灭，牌匾使用底色、阴影与金属度。幕墙外皮通过零材质 `_Gls.fbx`，夜间窗光仅用零材质 `_Win.fbx`，跳过塔身设备层和招牌。校验器返回 `0 error(s)`。

### 六视图目检

Cycles 渲染使用 Geometry 的 Backfacing 输出控制 Transparent BSDF。特殊网格的预览着色器仅在保存工程及导出后临时添加。六图逐张检查，未见意外破洞、反面黑斑、截字、遮挡或构件浮空。塔顶钢架为空透结构，裙楼的深色矩形是实景熄屏。

| 视图 | 检查内容 |
| --- | --- |
| [海侧正立面](../02_Blender_Models/P7_U7_Shimao/previews/01_seafront.png) | 两塔轮廓、横肋和塔名 |
| [45° 斜视](../02_Blender_Models/P7_U7_Shimao/previews/02_oblique.png) | 幕墙收分、转角脊与裙楼衔接 |
| [城市侧背面](../02_Blender_Models/P7_U7_Shimao/previews/03_city.png) | 竖肋、斜向变宽段及反侧招牌方向 |
| [顶视](../02_Blender_Models/P7_U7_Shimao/previews/04_plan.png) | 双塔间距、底座对中、雨篷与广场边界 |
| [冠部特写](../02_Blender_Models/P7_U7_Shimao/previews/05_crown.png) | 斜撑、环梁、设备间、吊臂与世茂字标 |
| [商业入口](../02_Blender_Models/P7_U7_Shimao/previews/06_emall.png) | 门框、雨篷、店招、灯柱及花池落地 |

CS2 编辑器挂载、游戏内昼夜切换和实际摆放验收留给统一总装阶段。

## 双语本地化片段

### en-US

```json
{
  "Assets.NAME[XMUShimaoTwinTowers]": "Xiamen Shimao Twin Towers",
  "Assets.DESCRIPTION[XMUShimaoTwinTowers]": "Two sail-shaped towers rise above the waterfront near Xiamen University. Their silver ribs frame a curved shopping podium and a seaside plaza. Place this 300 m landmark along the coast."
}
```

### zh-HANS

```json
{
  "Assets.NAME[XMUShimaoTwinTowers]": "厦门世茂海峡大厦双子塔",
  "Assets.DESCRIPTION[XMUShimaoTwinTowers]": "厦大近旁的海岸线上，两座风帆形高塔由弧形商业裙楼相连，银蓝色幕墙下是临海步行广场。这座高达 300 米的地标可沿海岸自由摆放。"
}
```
