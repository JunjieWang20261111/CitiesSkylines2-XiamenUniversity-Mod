# M1 Milestone Release Notes — `v0.1.0-m1`（厦门大学 · 群贤楼 + 陈嘉庚铜像）

> **发布状态**：✅ 已完成 Cities: Skylines II `v1.7.0f1` 正常游戏实机验收  
> **归档产物**：`07_Build_Releases/M1_v0.1.0/XMUQunxianHall.cok`（注：`.cok` 二进制大文件由 `.gitignore` 排除，不入 Git 历史，请在发布 GitHub Release 时直接作为 Release 附件上传）

---

## 一、构建校验信息（Artifact Verification）

| 项目 | 数值 |
| :--- | :--- |
| **文件名** | `XMUQunxianHall.cok` |
| **文件大小** | `19.78 MB`（`20,740,277 bytes`） |
| **构建时间** | `2026-12-22 22:18:48` |
| **SHA-256** | `F2D27249E4739A05CDE7954414264439B7FE6888006C0FAACFE12BED35CE11A2` |
| **内部打包条目** | 共 `76` 项（含主楼 + 铜像 + 全套 LOD0/LOD1/LOD2 + `_Win` 视差窗 + 10 张虚拟贴图 + 自定义图标 + `en-US` / `zh-HANS` 双语 `.loc`） |
| **适用游戏版本** | Cities: Skylines II `v1.7.0f1`（纯资产 `.cok` 模组，零 C# 代码依赖） |

---

## 二、M1 包含内容与游戏内平衡数值

1. **核心大学主楼：`XMUQunxianHall`（厦门大学 · 群贤楼 / Xiamen University - Qunxian Hall）**
   * **建筑规格**：1:1 实景测绘 `78m × 33m × 21.8m`（含 3 层中部主楼、东西对称 2 层拱券翼楼、北侧 2 层平顶校园规划建设馆）；现貌翠绿琉璃筒瓦 + 暖红底瓦重檐三川燕尾脊、“賢 群”石匾、五盏彩绘宫灯垂花、`_Win` 视差室内夜景窗与冬季除雪遮罩。
   * **地块与广场**：`12 × 12` 格（`96m × 96m`），含 7 块零重叠花岗岩广场/草坪（`ObjectSubAreas`）、4 段精准半圆绕坛隐形人行路径（`ObjectSubNets`）、三拱门内隐藏生成点 + 南国棕榈/路灯/长椅（`ObjectSubObjects`），正南中轴 `X ∈ [-16, +16], Z ∈ [+36, +48]` 已预留给 **M2 老“大南校门”** 附着扩展。
   * **游戏平衡数值**：综合性大学（Level 4）｜初始容量 **`1,000`**｜建造成本 **`₡800,000`**｜月维护 **`₡55,000`**｜教职工 **`85`**。
   * **LOD 优化**：LOD0 `9,492 面` → LOD1 `4,330 面` → LOD2 `598 面`（经 `settings.json` 共享主贴图，零重复显存开销）。
2. **独立自定义 Prop：`XMUTanKahKeeStatue`（陈嘉庚铜像及圆形花坛）**
   * **建模与材质**：体素融合 1950 年代三件套西装与手持礼帽/手杖立像 + 未减面高模肖像头雕 + Cycles 24 采样 1024×1024 烘焙 AO + 氧化古青铜 PBR + 繁体楷书鎏金铭文石座 + 无缝红花绿篱圆形花坛。
   * **LOD 优化**：LOD0 `14,628 面` → LOD1 `3,272 面` → LOD2 `246 面`。

---

## 三、本地安装与测试方法

1. 将 `XMUQunxianHall.cok` 复制至：  
   `%USERPROFILE%\AppData\LocalLow\Colossal Order\Cities Skylines II\.packages\`
2. 完整重启游戏，进入存档后在 **教育与研究 → 大学** 菜单即可看到带自定义群贤楼图标的 **“厦门大学·群贤楼”**。
