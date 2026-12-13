# 🤖 3D 物体 AI 识别展示系统 — ModelNet40 × PointNet-lite

用户拖入任意 3D 模型（OBJ/STL/PLY/OFF），浏览器内**纯 JS 前向推理**识别 40 类物体，
展墙同步高亮命中类别并给出 40 类概率分布。模型为 **PointNet-lite**：纯 numpy 手写训练
（无深度学习框架），导出 weights.bin 后完全离线推理。三段幂等流水线：
官方 zip 下载 → 解析/采样/训练 → Three.js 离线网页。
求职作品集项目三，展示 3D 几何处理、轻量深度学习工程与 Web 3D 交互开发的复合能力。

![展墙](screenshot-wall.png)

## 快速开始

```bash
cd model-classifier
python -m http.server 8793
# 浏览器打开 http://127.0.0.1:8793
```

无构建工具、无外部请求（three.js r186 与全部模型/权重均已本地化），克隆即用。

## 操作

| 操作 | 效果 |
|---|---|
| 🎲 随机测试 | 随机抽取一个样本（train/test 各 80 个池）：模型点云化 → 特征扫描 → 神经网络推断 → 概率条形图 → 飞向展墙命中格，并给出真实类别对错判定 |
| 📤 上传模型识别 / 拖入文件 | 支持 OBJ · STL · PLY · OFF，本地解析 + 表面积加权采样 1024 点 → 识别，展墙高亮预测类别 |
| 点击展格 | 详情卡：训练/测试双样本元数据（id、面数、顶点、采样点数）+ 单样本演示按钮 |
| 悬停展格 | tooltip：中文类名 · 英文类名 · 面数 |
| 拖拽 / 滚轮 / R | 环视 / 缩放 / 复位视角 |
| Esc | 关闭弹窗 |

## 展墙

40 类 × 10×4 网格，每类两个代表样本（**train + test 各 1**，按类内面数中位数就近挑选），
展格展台 + 自转网格 + 中英文铭牌；中央演示台承载点云化/扫描/推断全流程动画。

## AI 模型（诚实性）

- **架构**：PointNet-lite —— 逐点共享 MLP(3→64→128→256，BatchNorm+ReLU) → 逐点 max-pool →
  FC(128，BN+ReLU+Dropout0.5) → 40 类 softmax，共 79,656 参数（`model.json.metrics.params` 实测）。
  不含 T-Net 对齐层（轻量版），以**随机偏航旋转增强**替代，因此上传任意朝向的模型也可识别。
- **训练**：纯 numpy 实现（Adam + BatchNorm + Dropout + max-pool 反传 scatter，全部手写），
  ModelNet40 官方 train 9,843 样本，每样本表面积加权采样 1024 点；训练期每 batch 随机取
  512 点子集 + 偏航旋转 + σ=0.02 抖动增强。
- **测试集成绩（官方 test 2,468 样本，1024 点，导出权重）**：OA **59.6%**，top-5 **88.5%**。
  参考：PointNet 原论文（T-Net 完整版）约 89.2% OA —— 本模型为求职演示用途的轻量实现，
  误差主要来自无 T-Net 与全局特征维度缩减，页面顶部徽标即为真实测试集 OA。
- **当前权重状态**：`training_report.json` 仅有 4 个 epoch（`status="training"`，best epoch=4），
  本仓库 `weights.bin` 即来自该次运行，**不是 40 epoch 完整训练**；页面徽标显示的 59.6% 与此对应。
- **推理**：浏览器端纯 JS 矩阵运算（无 TensorFlow.js 等运行时），单次前向约 50-100ms；
  BN 折叠进卷积权重后推理。
- **输入约定**：任意模型 → 三角形汤 → 表面积加权采样（与训练管线同一实现规则）→
  质心归零 + 最大半径归一（PointNet 标准预处理）。
- 页面内置"演示命中率 n/N"会话统计与真实类别对比，识别失误如实展示——这是轻量模型的诚实边界。

## 数据与诚实性

- **数据**：普林斯顿 ModelNet40 官方归档 `ModelNet40.zip`（1.90GB，modelnet.cs.princeton.edu，
  2026-11-29 官方直下），12,311 个 CAD 网格 / 40 类（train 9,843 / test 2,468）。
- **官网直链曾 404**：旧路径 `/ModelNet/ModelNet40.zip` 已失效，当前有效直链为根路径
  `/ModelNet40.zip`；官方主机对本网络限速 ~10KB/s/连接，`scripts/fetch_modelnet40.py`
  以 48 连接分片并行下载（8MB/片，断点续传 + 分片校验）。
- **展示模型挑选**：每类取面数最贴近类内中位数的模型（train/test 各一），确定性可复现；
  面数 >30k 的模型用体素顶点聚类减面至 ~15k（仅展示用途，manifest 中 `decimated` 标记）。
- **点云包**：`assets/showcase_points.bin` 为 80 个展示模型 × 2048 采样点的 float32 紧凑二进制，
  manifest 逐项给出偏移；采样种子固定，全管线可复现（build_dataset 内置逐位一致性抽检）。
- 数据 © Princeton ModelNet40（研究用途），页面"说明"弹窗已注明来源与许可语境。

## 重建管线（数据更新时）

```bash
# ① 下载（48 连接分片并行，断点续传；完成后自动校验中央目录+抽样头）
python -I scripts/fetch_modelnet40.py --check

# ② 解压 + 结构自检（40 类 / 9,843+2,468 划分完整性）
python -I scripts/extract_dataset.py

# ③ 展示资产：每类 2 代表模型 → GLB + 2048 点云包 + manifest（确定性挑选）
python -I scripts/build_showcase.py --check

# ④ 训练集：全量 12,311 OFF → 1024 点 float16 npz（耗时视机器而定）
python -I scripts/build_dataset.py --check

# ⑤ 训练 PointNet-lite（纯 numpy，Adam，早停）→ weights.bin + model.json + 报告
# 完整训练建议 40 epoch；当前仓库权重来自 4 epoch 运行，重跑后用新报告替换 README 数字
python -I scripts/train_pointnet.py --points 512 --epochs 40

# ⑥ 管线自检
python -I scripts/train_pointnet.py --eval    # 重载导出权重复测 OA
```

全部脚本 `--check` 可独立校验；数据落地 `data_raw/`（已 gitignore），仓库内只保留
GLB/点云包/权重等**最终资产**与脚本。

## 技术要点

- **手写深度学习组件**：BatchNorm（训练 batch 统计 + 推理 running stats）、max-pool 反传的
  argmax scatter、Dropout inverted 缩放、Adam（bias-corrected）——训练前通过有限差分梯度
  校验（相对误差 <2%）与 8 样本过拟合自检。
- **浏览器推理**：weights.bin 按层偏移切分为 Float32Array，BN 以 scale/shift 预折叠，
  conv 即行主序矩阵乘（~91 MFLOP/次，50-100ms）。
- **健壮性**：tween 同时由 rAF 与 300ms 定时器驱动（标签页被挂起时动画仍能完成）；
  页面错误探针（window error/unhandledrejection → 角标）；上传解析全程本地、失败给出中文提示。
- **演示权重模式**：仓库初始 weights.bin 为随机初始化桩（模型结构一致，页面徽标提示
  "演示权重"），跑完管线第 ⑤ 步即被真实训练权重覆盖并自动显示测试集 OA。
