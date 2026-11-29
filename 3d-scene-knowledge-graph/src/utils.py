# -*- coding: utf-8 -*-
"""
公共工具：项目根目录定位 + 配置加载 + 路径解析
================================================================
为什么单独抽出来：
  项目要求"所有文件路径写入 config.yaml，代码中不硬编码路径"，
  因此各模块统一通过这里的 load_config() 拿配置、p() 把配置里的
  相对路径解析成绝对路径，避免路径逻辑散落在各处。
"""
from pathlib import Path

import yaml

# 项目根目录 = 本文件 (src/utils.py) 的上一级
ROOT = Path(__file__).resolve().parent.parent

CONFIG_PATH = ROOT / "config" / "config.yaml"


def load_config() -> dict:
    """读取 config/config.yaml，返回配置字典。"""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def p(cfg: dict, key_path: str) -> Path:
    """
    按 'a.b.c' 的形式从配置取路径值，并解析为绝对路径。
    相对路径一律以项目根目录为基准（与 config.yaml 的注释约定一致）。
    """
    node = cfg
    for k in key_path.split("."):
        node = node[k]
    path = Path(node)
    return path if path.is_absolute() else ROOT / path


def ensure_dir(path: Path) -> Path:
    """确保目录存在（等价 mkdir -p），返回该目录。"""
    path.mkdir(parents=True, exist_ok=True)
    return path


def set_stdout_utf8():
    """Windows 控制台默认编码可能不是 UTF-8，打印中文前统一切换。"""
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass  # 非 Windows 环境或已是 UTF-8 时忽略
