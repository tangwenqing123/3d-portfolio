# 3D 人-场景交互知识图谱

把"3D 室内场景 + 参数化人体 + 人-场景接触交互"融合成知识图谱，
并用纯静态 Three.js 网页做可视化演示（类比驾校练习车的"虚拟经验练习场"）。

## 当前进度
- [x] 第1步 项目骨架 + 配置 + 数据下载脚本 + 场景加载（合成场景可立即运行）
- [ ] 第2步 SMPL-X 人体生成 + 导出 GLB
- [ ] 第3步 交互计算引擎（KD 树接触判定）
- [ ] 第4步 知识图谱 JSON 生成
- [ ] 第5步 HTML 可视化 Demo（Three.js）
- [ ] 第6步 查询与联动

## 快速开始

```bash
pip install -r requirements.txt
python src/main.py             # 第1步：打印场景物体清单，生成 web/assets/scene.glb
python src/download_data.py    # 查看三个数据集的就位状态与注册获取指引
```

## 数据说明（磁盘 50GB 约束下的分阶段方案）

| 数据 | 用途 | 大小 | 获取方式 |
|---|---|---|---|
| 合成客厅场景 | 降级方案，无需下载即可跑通全流程 | 0 | 程序生成 |
| Matterport3D | 真实 3D 场景（1 个场景） | ~250MB | [官网](https://niessner.github.io/Matterport/)注册签署协议 |
| SMPL-X | 参数化人体模型 | ~100MB | [官网](https://smpl-x.is.tue.mpg.de)注册 |
| PROX | 人-场景接触标注 | 1-2GB | [官网](https://prox.is.tue.mpg.de)学术协议；未获取时用几何接触计算降级 |

所有路径集中在 `config/config.yaml`；真实数据放入 `data/raw/` 后，
把 `paths.scene_source` 改为 `matterport3d` 即可从合成场景一键切换真实场景。
