# -*- coding: utf-8 -*-
"""
主流程入口
================================================================
分阶段流水线（随开发推进逐步点亮）：
  [第1步] scene       场景加载 -> 物体清单 + scene.glb         （可用）
  [第2步] person      人体生成 -> person*.glb                  （可用）
  [第3步] interaction 接触计算 -> 交互关系                      （可用）
  [第4步] kg          知识图谱 -> web/knowledge.json            （可用）
  [第5步] web         前端可视化 Demo                            （待开发）

用法（在项目根目录执行）：
  python src/main.py                 # 运行所有已完成的阶段
  python src/main.py --stage scene   # 只运行场景阶段
"""
import argparse
import sys
from pathlib import Path

# 保证 python src/main.py 与 python -m src.main 两种方式都能导入 src 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils import load_config, set_stdout_utf8
from src import (scene_loader, person_model, interaction_engine,
                 knowledge_graph, person_animation)

# 阶段注册表：阶段名 -> (一句话说明, 处理函数)。后续步骤在这里追加。
STAGES = {
    "scene": ("加载场景、提取物体清单、导出 scene.glb", scene_loader.run),
    "person": ("生成 SMPL-X 人体（站/坐/靠）、导出 person*.glb", person_model.run),
    "interaction": ("cKDTree 接触计算、分类 坐/站/靠/触摸 交互", interaction_engine.run),
    "kg": ("组装三元组知识图谱 -> web/knowledge.json", knowledge_graph.run),
    "anim": ("生成人物动画（呼吸/走路/坐下/挥手，morph targets）", person_animation.run),
}


def main():
    set_stdout_utf8()
    parser = argparse.ArgumentParser(description="3D人-场景交互知识图谱 主流程")
    parser.add_argument("--stage", default="all",
                        choices=["all", *STAGES.keys()],
                        help="要运行的阶段，默认 all = 按顺序运行全部已完成阶段")
    args = parser.parse_args()

    cfg = load_config()
    print(f"====== {cfg['project']['name']} v{cfg['project']['version']} ======")

    todo = list(STAGES.items()) if args.stage == "all" else [(args.stage, STAGES[args.stage])]
    for name, (desc, fn) in todo:
        print(f"\n>>> 阶段 [{name}]: {desc}")
        fn(cfg)
    print("\n全部阶段执行完毕。")


if __name__ == "__main__":
    main()
