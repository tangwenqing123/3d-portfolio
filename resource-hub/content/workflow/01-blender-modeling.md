# 工作流 1/5 · Blender 建模与优化

> 对应 `data/workflow.json` step-1。目标：把模型建出来之前，先想清楚它要在 Web 上跑。

## 为什么 Web 建模和影视建模不是一回事

影视渲染可以每帧几分钟，Web 端每帧只有 **16.6ms**（60fps）。所以建模阶段就要定预算：

| 对象类型 | 三角面预算 | 说明 |
|---|---|---|
| 单个主体模型（产品/道具） | 5,000 ~ 50,000 | 页面工作流给出的区间 |
| 场景级单体建筑 | 2,000 ~ 20,000 | 参考 city-roam：1140 栋共 33 万三角面 |
| 背景批量物件 | < 500 / 个 | 用 InstancedMesh 复用一份几何体 |

## 四个关键动作

### 1. 多边形控制
- 优先用修改器非破坏建模（Subdivision、Bevel、Solidify），导出前 Apply。
- 圆柱/圆孔的段数按"观众最近的观看距离"定：手持展示件 32–48 段，远处背景 8–12 段。
- Blender 实测面数：`Viewpoint → Statistics` 勾选后视口直接显示 tris。

### 2. UV 展开
- 起步用 **Smart UV Project**（UV Editing → Smart UV Project，角度限 66°、边距 0.02）；精细贴图再手动调接缝。
- 接缝藏在背面、凹缝、被遮挡处；展开后检查 UV 网格是否重叠。
- 将来要烘焙 Base Color 的话（工作流 2/5），现在就保证 UV 不重叠——烘焙是按 UV 像素投射的。

### 3. 坐标系转换
- Blender 是 **Z-up**（+Z 朝上、单位米），glTF 是 **Y-up**。好消息：Blender 的 glTF 导出器**默认自动转换**，不需要手动旋转模型。
- 坑点：如果你在 Blender 里用脚本摆过场景（如 city-roam 的 `build_city.py`），注意 `bpy` 里的 `(x, y, z)` 与导出后 Three.js 里的 `(x, z, -y)` 对应关系——先导一个小方块在 Three.js 里确认朝向，再上量。
- 比例：保持 1 单位 = 1 米，相机和物理参数都依赖它。

### 4. 命名规范
- 页面约定：**材质名__零件名**（如 `steel__gear_body`）。好处是 GLB 加载后可直接 `scene.getObjectByName()` 定位零件，做信息卡/高亮（parts-showcase 的零件交互就是这么做的）。
- 导出前清理：Blender 大纲视图里删掉孤立的空物体、隐藏的辅助体；重复命名会被导出器加后缀，破坏约定。

## 实战参考（本作品集）

- `city-roam/scripts/build_city.py`：Blender 5.0 headless 批量挤出 1140 栋建筑 + 取向探针自检，全程 bpy 脚本化，无 GUI。
- `parts-showcase/scripts/generate_parts.py`：10 个机械零件参数化生成，含几何自检（封闭性/法线/归一化）。

## 检查清单

- [ ] 面数在预算内（Statistics 确认 tris 数）
- [ ] UV 无重叠、接缝合理
- [ ] 物体原点在合理位置（便于旋转/定位）
- [ ] 应用全部变换（Ctrl+A）——未应用的旋转/缩放会导致导出后朝向诡异
- [ ] 命名符合「材质名__零件名」约定，无遗留默认名 Cube.001
