# 工作流 6/6 · Blender 电影制作全流程

> 对应 `data/workflow.json` step-6。目标：从剧本到成片的完整短片/产品影片管线，全部用 Blender 生态闭环（含已安装的镜头技能）。

## 全流程总览

```
剧本/分镜 → 资产（建模/材质）→ 绑定 → 布局/动画 → 灯光 → 渲染 → 合成 → 剪辑/音频
   ↓Grease Pencil    ↓教程01/02    ↓Rigify   ↓相机块      ↓HDRI   ↓EEVEE/Cycles ↓合成节点  ↓VSE
```

与 Web 管线的关系：前 5 步教程（01–05）解决"资产进网页"；本步解决"资产变影片"。同一条资产管线，两个出口。

## 1. 前期：剧本与分镜

- 分镜（Storyboard）：Blender **Grease Pencil** 画 2D 分镜，直接在 3D 场景里叠加构图。
- 动态分镜（Animatic）：分镜 + 临时音轨排进 **Video Sequence Editor (VSE)**，定节奏后再进 3D。
- 镜头语言参考：本机已装的镜头技能即单镜头脚本——`turntable`（360 转台）、`crane-shot`（升降揭示）、`dolly-rotate`（推轨环绕）、`slow-zoom`（缓推）、`perfect-loop`（无缝循环）、`dynamic-full-loop`（变速全周）。产品影片可直接组合。

## 2. 资产与绑定

- 建模/UV/材质：完全复用工作流 1–2（面数预算放宽——影视渲染不吃 16ms 帧预算，但 UV 与命名规范照旧）。
- 角色绑定：**Rigify** 附加项一键生成人体骨架（Add-ons → Rigify → Generate），Meta-Rig 对位后自动建控制。
- 硬表面/道具：可不做全套绑定，用 Empty + 约束做相机跟随即可。

## 3. 布局与动画

- 布局（Layout）：把最终资产搭进场景，定机位与规模——相机用 **Camera Marker（绑定标记）** 切切。
- 动画：关键帧 + Graph Editor 曲线；行走循环用 Rigify 自带 Walk Cycle；群体用 Crowds 附加项或实例化。
- 相机动画：跟随约束（Follow Path / Track To）+ 已装镜头技能的参数化路径。

## 4. 灯光与渲染

- 灯光：HDRI 环境（本机已装 `polyhaven-studio-setup` / `polyhaven-scene-builder` 技能可直接调用）+ 三点灯补造型（教程 02/产品布光技能同样适用于影视镜头）。
| 渲染器 | 适用 | 关键设置 |
|---|---|---|
| **EEVEE**（Next） | 产品短片/迭代预览 | 开 Raytracing、SSAO、Bloom；分辨率 1080p 起 |
| **Cycles** | 终稿/写实 | 采样 128–256 + OpenImageDenoise；Light Tree 开 |
- 输出：格式选 **PNG 序列帧**（可断点续渲、可重压编码），编码交付用 FFmpeg/内置 H.264。
- 农场：单机优先；多机用 Command Line 渲染（`blender -b scene.blend -s 1 -e 240 -a`）分帧段。

## 5. 合成与剪辑

- 合成（Compositor）：节点树做景深/辉光/调色；**Cryptomatte** 层选物体单独调——渲输出时勾 Cryptomatte pass。
- 剪辑（VSE）：序列帧 + 音轨编排，转场用 Cross，成片直接 `Render Animation → FFmpeg video`。
- 音频：Blender 只做对位，精细混音建议导出多轨后处理。

## 6. 学习工业级流程（开源电影工程）

- [Sintel](https://www.sintel.org/) 与 [Blender Studio](https://studio.blender.org/)：Spring / Sprite Fright / Charge 等开放电影**全套工程文件可下载**，直接拆解专业管线（资源收录在 `data/resources.json`）。
- 画廊：[blender.org/gallery](https://www.blender.org/gallery/)。

## 与 Web 3D 的衔接（本作品集主线）

影片用的资产想上网页？套工作流 1–3 降面烘焙导出 GLB；镜头想上网页？用已装 `threejs-export` 一键生成查看器，或按矩阵 `showcase-polish` 组合相机技能出产品展示动画。

## 检查清单

- [ ] 动态分镜定稿后再进 3D（返工成本最低的关口）
- [ ] 资产命名/UV 规范沿用教程 01（两个出口共用一条管线）
- [ ] EEVEE 预览迭代 → Cycles 只渲终稿（渲染时间差 10 倍以上）
- [ ] 输出 PNG 序列帧 + Cryptomatte pass（合成留后路）
- [ ] 成片 1080p/H.264，音画对位在 VSE 核对
- [ ] 资产若需上网页，走教程 01–03 降面烘焙出 GLB
