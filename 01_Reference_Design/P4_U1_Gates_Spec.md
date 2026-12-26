# Phase 4 · U1 三座校门 XMUGatesUpgrade

2026-12-26 在 Blender 5.3.1 完成独立包检查。目标为 CS2 v1.7.0f1 的固定 BuildingExtensionPrefab，挂接到 XMUCampusBase 的 (0, 0, 0)，相对旋转为零，比例为 1。学生容量增量 0，造价 ₡180,000，月维护费 ₡6,000。公共本地化、全校合装及游戏内验收留待终审。

## 位置与通行

逐项读取 CS2_Campus_Blueprint_v4.json 的 upgrade_1_gates，按 Blender X = cs2_x、Y = −cs2_z 生成世界坐标。大南和西村两座门的校外面朝西，建模时对门的局部正反面做了 180° 选择，门轴与蓝图一致。主网格、两级 LOD 和窗网格均以世界原点为对象原点。

以下为模型测量值，单位 m。包围盒按各门自身轴向测量，含铺装和顶檐。净宽采用两侧铺装之间的保守值，净高按基座既有沥青路面以上的通行矩形下限计算。

| 槽位 | CS2 X、Z、rotY | Blender X、Y | 宽 × 深 × 高 | 净宽下限 | 净高下限 |
| --- | --- | --- | --- | ---: | ---: |
| gate_danan 大南 | −51.7、−203.0、−77.6° | −51.7、203.0 | 37.00 × 7.625 × 21.12 | 9.74 | 6.20 |
| gate_xicun 西村 | −390.0、28.4、−72.4° | −390.0、−28.4 | 38.12 × 5.75 × 11.97 | 28.20 | 5.60 |
| gate_baicheng 白城 | 328.9、340.0、0° | 328.9、−340.0 | 46.79 × 9.57 × 24.15 | 9.75 | 13.63 |

参考 P4_U1U4_Photos 下三组共 20 张实景。大南保留三孔拱券、双排柱、灰色拱石和玫瑰色阶梯山花。西村保留弧形两翼、金字和悬挑雨篷。P3 西村门处有两股分开的道路，主跨加宽到同时跨越两股路，右侧铺装切角让开路缘。白城以高拱、分级收顶、石狮和低廊连接两翼。校名取自大南和西村正面照片提取的二值笔画，白城复用大南字形并改用深色表面。石狮和浮雕为低面数近似。形体尺寸根据照片比例和道路净空选定。

脚本以只读方式加载 P3 主网格，对每个 LOD 和窗网格的低位面做投影分离轴测试。大南、西村、白城分别检查 12、20、8 个邻近的朝上面片，均未压住道路或路缘。各门定向包围盒与蓝图 193 项轮廓的三角剖分无交叠。铺装面 Z = 0.240，裙边至 0.000。道路、围墙、草地仅作渲染参照，均未写入 FBX。

## 网格与贴图

| FBX | 顶点 | 多边形 | 三角形 | 材质数 |
| --- | ---: | ---: | ---: | ---: |
| XMUGatesUpgrade | 7,418 | 5,408 | 10,546 | 1 |
| XMUGatesUpgrade_LOD1 | 2,846 | 1,951 | 3,804 | 1 |
| XMUGatesUpgrade_LOD2 | 438 | 290 | 574 | 1 |
| XMUGatesUpgrade_Win | 192 | 48 | 96 | 0 |

经 Blender 重新导入四个 FBX 复核。LOD1 面数占主网格 36.08%。全部导出对象 low_horiz(<0.10m) = 0、down_horiz = 0。三层实体网格采用同名材质 XMUGatesUpgrade，settings.json 共享贴图映射共 10 条。岗亭、白城侧翼的夜窗仅使用无材质 _Win，日间效果在 QA 中用临时玻璃着色器模拟。

五图均为 2048 × 2048。BaseColor 的 Alpha 全为 255。Normal 由高度场生成，采用 OpenGL +Y。MaskMap 的 B 最大值和 Emissive 三通道最大值均为 0。ControlMask 的 RGB 全零，A 在窗框、拱底、牌匾等处去雪。贴图校验器输出 0 error(s)。

## 复现

在仓库根目录运行以下 PowerShell 命令。两张 PBM 字形源位于 03_Texture_Sources/P4_U1_Gates，构建无需原始照片。渲染需已有 02_Blender_Models/P3_CampusBase/XMUCampusBase_Master.blend。

~~~powershell
py -B 06_Scripts/generate_p4_u1_textures.py
& E:/Blender/blender.exe -b --factory-startup -t 4 --python-exit-code 1 -P 06_Scripts/build_p4_u1_gates.py
py -B 06_Scripts/pack_cs2_textures.py --validate --name XMUGatesUpgrade --dir 04_ProjectFiles/XMUGatesUpgrade
~~~

主文件为 02_Blender_Models/P4_U1_Gates/XMUGatesUpgrade_Master.blend。导入素材位于 04_ProjectFiles/XMUGatesUpgrade。

## Cycles 单面目检

材质使用 Geometry 的 Backfacing 输出切换至 Transparent BSDF。核查了 previews 内 12 张 1280 × 900 PNG。三门正面校名完整无遮挡，斜角与背面未见破洞、黑面或浮空。顶视检查门柱、前场落位及让路情况。图中的远处路面断头和场地边缘为 P3 底图背景。未进行 CS2 游戏内夜间测试。

| 位置 | 正立面 | 斜角 | 背面 | 道路对齐 |
| --- | --- | --- | --- | --- |
| 大南 | [山花与金字](../02_Blender_Models/P4_U1_Gates/previews/gate_danan_front.png) | [柱廊与岗亭](../02_Blender_Models/P4_U1_Gates/previews/gate_danan_corner.png) | [三孔拱底](../02_Blender_Models/P4_U1_Gates/previews/gate_danan_rear.png) | [思明南路](../02_Blender_Models/P4_U1_Gates/previews/gate_danan_top.png) |
| 西村 | [金字门额](../02_Blender_Models/P4_U1_Gates/previews/gate_xicun_front.png) | [弧墙](../02_Blender_Models/P4_U1_Gates/previews/gate_xicun_corner.png) | [岗亭](../02_Blender_Models/P4_U1_Gates/previews/gate_xicun_rear.png) | [两股道路](../02_Blender_Models/P4_U1_Gates/previews/gate_xicun_top.png) |
| 白城 | [高拱校名](../02_Blender_Models/P4_U1_Gates/previews/gate_baicheng_front.png) | [侧翼石柱](../02_Blender_Models/P4_U1_Gates/previews/gate_baicheng_corner.png) | [连廊窗带](../02_Blender_Models/P4_U1_Gates/previews/gate_baicheng_rear.png) | [南侧入口](../02_Blender_Models/P4_U1_Gates/previews/gate_baicheng_top.png) |

## 本地化待合入

### en-US

~~~json
{
  "Assets.NAME[XMUGatesUpgrade]": "Xiamen University – Campus Gates",
  "Assets.DESCRIPTION[XMUGatesUpgrade]": "Add the three gateways to the Siming campus. Enter beneath the arches of Danan Gate, pass through the curved stone wings of Xicun Gate, or take the coastal approach to Baicheng Gate."
}
~~~

### zh-HANS

~~~json
{
  "Assets.NAME[XMUGatesUpgrade]": "厦门大学三座校门",
  "Assets.DESCRIPTION[XMUGatesUpgrade]": "为思明校区增建三座校门。大南校门以三孔拱券迎客，西村校门向两侧舒展石墙，白城校门的高拱面朝海岸。"
}
~~~
