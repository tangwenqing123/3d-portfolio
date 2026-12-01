# -*- coding: utf-8 -*-
"""
人体生成模块（第2步核心）
================================================================
这一步在做什么：
  把"参数化人体模型 SMPL-X"变成可在场景中摆放、可被第3步交互引擎
  使用的人体网格（vertices/faces），并导出前端 Three.js 可渲染的 GLB。

双路径设计（为什么）：
  - 真实路径：加载 SMPLX_NEUTRAL.pkl（官方注册下载），用 smplx 库前向
    计算出 10475 顶点的高保真人体；姿态用内置预设（站/坐/靠），
    第3步将接入 PROX 真实姿态参数。
  - 降级路径：找不到模型文件时，用胶囊体程序拼装"人体替身"，
    保证最小可运行（与合成场景同一降级思路）。

关键技术点：
  - SMPL-X 的姿态 = 每个关节的轴角(axis-angle)旋转，body_pose 是
    21个身体关节 x 3 = 63 维向量。我们用"关节名 -> 轴角"的可读字典
    定义姿态，再按固定顺序展开成向量。
  - 坐姿的本质：大腿前抬~90°(hip) + 小腿自然垂下(knee)；
    倚靠的本质：脊柱多段小幅后倾。数值经过包围盒校验（运行时打印诊断）。
  - 模型正面朝向用"脚尖"自动探测：SMPL-X 的 foot 关节位于脚趾处，
    脚趾相对脚踝的前后偏移暴露了模型正面朝 +z 还是 -z。
"""
import json
from pathlib import Path

import numpy as np

from src.utils import load_config, p, ensure_dir

# 皮肤颜色（RGBA 0~1），导出 GLB 时作为顶点色
SKIN_COLOR = (0.85, 0.64, 0.54, 1.0)

# SMPL-X body_pose 向量中 21 个身体关节的固定顺序（顺序错一个关节姿态就乱，
# 这是 SMPL-X 官方定义，不可改动）
SMPLX_BODY_JOINTS = [
    "left_hip", "right_hip", "spine1", "left_knee", "right_knee",
    "spine2", "left_ankle", "right_ankle", "spine3", "left_foot",
    "right_foot", "neck", "left_collar", "right_collar", "head",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
]

# ------------------------------------------------------------------
# 姿态预设（关节名 -> 轴角[弧度]，未列出的关节保持 0 = T-pose 站姿）
# 约定：模型正面朝 +z。x 轴旋转控制前后弯曲：
#   hip  x=-1.45 -> 大腿前抬~83°；knee x=+1.50 -> 小腿向下摆回垂直；
#   spine x=-0.12 -> 躯干后倾（倚靠）。
# 若探测到模型原生朝向是 -z，运行时会把 x 角度取反并整体翻转 180°，
# 因此这里的数值始终按"正面朝 +z"书写，无需关心模型文件的朝向。
# ------------------------------------------------------------------
POSE_PRESETS = {
    "stand": {},                       # 标准站姿（T-pose，双臂平展）
    "sit": {                           # 坐姿（大腿前抬~95°，让脚底恰好落地）
        "left_hip":   [-1.65, 0.0, 0.05],
        "right_hip":  [-1.65, 0.0, -0.05],
        "left_knee":  [1.50, 0.0, 0.0],
        "right_knee": [1.50, 0.0, 0.0],
    },
    "lean": {              # 倚靠：躯干小幅后倾(臀/背贴墙)，头微前倾离开墙面
        "spine1": [-0.05, 0.0, 0.0],
        "spine2": [-0.05, 0.0, 0.0],
        "spine3": [-0.02, 0.0, 0.0],
        "neck":   [0.10, 0.0, 0.0],
    },
    "touch": {             # 触摸：右臂前平伸（实测探针：手腕前伸约0.4m、与肩同高）
        "right_shoulder": [-2.8, 0.0, 1.15],
    },
}


def _load_smplx_body(cfg):
    """加载 SMPL-X 模型（真实路径）。返回 smplx 身体模型对象。"""
    import smplx  # 延迟导入：未装 torch/smplx 时才触发降级路径
    model_file = p(cfg, "paths.smplx_model")  # data/raw/smplx/SMPLX_NEUTRAL.pkl
    if not model_file.exists():
        raise FileNotFoundError(f"未找到 SMPL-X 模型文件: {model_file}")
    gender = cfg["person"].get("gender", "neutral")
    # smplx 库按 model_path 目录 + gender 找 SMPLX_NEUTRAL.pkl
    body = smplx.SMPLX(model_path=str(model_file.parent), gender=gender,
                       ext="pkl", use_pca=False, flat_hand_mean=True)
    return body


def _pose_vector(pose_dict, x_sign=1.0):
    """关节名字典 -> 63 维 body_pose 向量（smplx 库要求的展开形式）。"""
    vec = np.zeros(len(SMPLX_BODY_JOINTS) * 3, dtype=np.float32)
    for name, angles in pose_dict.items():
        i = SMPLX_BODY_JOINTS.index(name)
        a = list(angles)
        a[0] *= x_sign  # 朝向翻转时，x(前后弯)与 z(左右摆)旋转角度取反
        a[2] *= x_sign  # （绕 y 轴 180° 等价于轴角 x、z 分量变号）
        vec[i * 3:(i + 1) * 3] = a
    return vec


def _forward_pose(body, pose_dict, x_sign=1.0, arm_down=None):
    """任意姿态字典 -> 人体网格顶点与关节（姿态预设与动画模块共用的核心）。"""
    import torch
    pose = dict(pose_dict)
    if arm_down:  # 合并"双臂自然下垂"的肩关节解（覆盖 T-pose）
        for joint_name, angle in arm_down.items():
            pose.setdefault(joint_name, [0.0, 0.0, angle])
    out = body(return_verts=True,
               body_pose=torch.from_numpy(_pose_vector(pose, x_sign)).unsqueeze(0))
    verts = out.vertices[0].detach().cpu().numpy().astype(np.float64)
    joints = out.joints[0].detach().cpu().numpy().astype(np.float64)
    return verts, joints


def _detect_facing(body, arm_down):
    """
    用零姿态的"脚尖/脚踝"前后偏移判断模型正面朝向。
    返回 (flip是否翻转180°, x角度符号, 前后偏移量)。
    """
    _, joints = _forward_pose(body, {}, 1.0, arm_down)
    front = joints[10][2] - joints[7][2]   # foot(脚趾) 与 ankle 的 z 差
    flip = front < 0
    return flip, (-1.0 if flip else 1.0), front


def _generate_smplx(body, preset_name, x_sign=1.0, arm_down=None):
    """前向计算：姿态预设 -> 人体网格。返回 (vertices, faces, joints)。"""
    verts, joints = _forward_pose(body, POSE_PRESETS[preset_name], x_sign, arm_down)
    return verts, np.asarray(body.faces), joints


def _fallback_body(preset_name):
    """
    降级人体替身：用胶囊体拼装简化人体（无需任何下载）。
    仅保证"最小可运行"，外形为示意性质。返回 (vertices, faces, joints)。
    """
    import trimesh
    from trimesh.geometry import align_vectors

    def seg(a, b, r):
        """在两点之间放一根胶囊体（充当骨头/肢体）。"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        m = trimesh.creation.capsule(radius=r, height=float(np.linalg.norm(d)))
        m.apply_transform(align_vectors([0, 0, 1], d / np.linalg.norm(d)))
        m.apply_translation((a + b) / 2)
        return m

    if preset_name == "sit":  # 坐姿替身（臀部落在座高0.42附近）
        parts = [
            seg((0, 0.50, 0), (0, 1.05, -0.02), 0.16),             # 躯干
            seg((0, 1.18, -0.03), (0, 1.40, -0.03), 0.10),         # 头
            seg((-0.14, 0.42, 0), (-0.14, 0.42, 0.42), 0.07),      # 左大腿
            seg((0.14, 0.42, 0), (0.14, 0.42, 0.42), 0.07),        # 右大腿
            seg((-0.14, 0.42, 0.42), (-0.14, 0.02, 0.44), 0.06),   # 左小腿
            seg((0.14, 0.42, 0.42), (0.14, 0.02, 0.44), 0.06),     # 右小腿
            seg((-0.24, 0.92, 0), (-0.24, 0.55, 0.28), 0.05),      # 左臂
            seg((0.24, 0.92, 0), (0.24, 0.55, 0.28), 0.05),        # 右臂
        ]
        pelvis = (0, 0.42, 0)
    else:  # stand / lean 共用站姿替身（lean 的精细后倾仅真实 SMPL-X 支持）
        parts = [
            seg((0, 1.02, 0), (0, 1.50, 0), 0.16),                 # 躯干
            seg((0, 1.64, 0), (0, 1.80, 0), 0.10),                 # 头
            seg((-0.09, 0.95, 0), (-0.09, 0.50, 0), 0.07),         # 左大腿
            seg((0.09, 0.95, 0), (0.09, 0.50, 0), 0.07),           # 右大腿
            seg((-0.09, 0.50, 0), (-0.09, 0.06, 0), 0.06),         # 左小腿
            seg((0.09, 0.50, 0), (0.09, 0.06, 0), 0.06),           # 右小腿
            seg((-0.22, 1.42, 0), (-0.55, 1.15, 0), 0.05),         # 左臂
            seg((0.22, 1.42, 0), (0.55, 1.15, 0), 0.05),           # 右臂
        ]
        pelvis = (0, 0.95, 0)
    mesh = trimesh.util.concatenate(parts)
    return (np.asarray(mesh.vertices, float), np.asarray(mesh.faces),
            np.array([pelvis], float))


def _auto_arm_down(body):
    """
    自动求解"双臂自然下垂"的肩关节旋转量。
    为什么需要：T-pose 双臂平展，站立/倚靠时既不自然，手臂还容易穿进
    墙体/家具；而轴角旋转方向与关节朝向有关，与其硬编码符号，不如
    对每个肩膀各试一次正/负旋转，取"手肘更低"的那个解（多花2次前向）。
    """
    import torch
    base = np.zeros(len(SMPLX_BODY_JOINTS) * 3, dtype=np.float32)
    idx = {n: i for i, n in enumerate(SMPLX_BODY_JOINTS)}
    solution = {}
    for sh, el in (("left_shoulder", "left_elbow"),
                   ("right_shoulder", "right_elbow")):
        candidates = []
        for s in (+1.0, -1.0):
            v = base.copy()
            v[idx[sh] * 3 + 2] = s * 1.15          # 绕 z 轴摆臂到体侧
            out = body(body_pose=torch.from_numpy(v).unsqueeze(0))
            j = out.joints[0].detach().cpu().numpy()
            drop = j[idx[el] + 1][1] - j[idx[sh] + 1][1]  # 手肘相对肩膀的高度差
            candidates.append((drop, s * 1.15))
        solution[sh] = min(candidates)[1]          # 手肘更低的解
    return solution


def _orient(verts, joints, flip, yaw=0.0):
    """
    姿态方向调整：
      flip: 探测到模型原生面向 -z 时，绕 y 轴旋转 180°；
      yaw : 绕 y 轴额外旋转（弧度），支持"背贴左墙时面向 +x"等任意朝向。
    """
    if flip:
        R = np.array([[-1.0, 0, 0], [0, 1.0, 0], [0, 0, -1.0]])
        verts, joints = verts @ R.T, joints @ R.T
    if yaw:
        c, s = np.cos(yaw), np.sin(yaw)
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        verts, joints = verts @ R.T, joints @ R.T
    return verts, joints


def _place(verts, joints, target, preset_name, butt_offset):
    """
    把人体平移到目标落位（世界坐标，米）：
      sit  : 骨盆关节对准 (座面高 + 臀部偏移)，让臀部恰好落在座面上；
      其它 : 网格最低点（脚底）对齐地面 y=0，骨盆的水平位置对准目标。
    """
    target = np.asarray(target, float)
    if preset_name == "sit":
        anchor = joints[0]                      # 骨盆关节中心
        tgt = target + np.array([0.0, butt_offset, 0.0])
    else:
        anchor = np.array([joints[0][0], verts[:, 1].min(), joints[0][2]])
        tgt = target
    delta = tgt - anchor
    return verts + delta, joints + delta


def _export_glb(verts, faces, out_path, node_name):
    """人体网格 -> GLB（顶点色皮肤材质，节点名供前端按名定位）。"""
    import trimesh
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    rgba = (np.array(SKIN_COLOR) * 255).astype(np.uint8)
    mesh.visual = trimesh.visual.ColorVisuals(mesh, face_colors=rgba)
    scene = trimesh.Scene({node_name: mesh})
    scene.export(file_obj=str(out_path))


def run(cfg=None):
    """第2步主流程：生成 站/坐/靠 三种姿态的人体并导出 GLB。"""
    cfg = cfg or load_config()
    placements = cfg["person"]["placement"]
    butt_offset = cfg["person"].get("butt_offset_m", 0.07)
    out_key = {"stand": "person_glb", "sit": "person_sit_glb",
               "lean": "person_lean_glb", "touch": "person_touch_glb"}

    # ---- 选择生成路径：真实 SMPL-X / 降级替身 ----
    body = None
    try:
        body = _load_smplx_body(cfg)
        print(f"[人体] 使用真实 SMPL-X 模型 ({cfg['person']['gender']})")
        use_smplx = True
    except Exception as e:
        use_smplx = False
        print(f"[人体] SMPL-X 不可用（{e}），自动降级为程序人体替身")

    # 双臂自然下垂求解（只需一次，三种姿态共用）
    arm_down = None
    if use_smplx:
        arm_down = _auto_arm_down(body)
        print(f"[人体] 双臂下垂自动求解(绕z轴弧度): {arm_down}")

    results, flip, x_sign = {}, False, 1.0
    for preset_name in ("stand", "sit", "lean", "touch"):
        if use_smplx:
            verts, faces, joints = _generate_smplx(body, preset_name, x_sign, arm_down)
        else:
            verts, faces, joints = _fallback_body(preset_name)

        # 朝向探测（用站姿首次前向的结果即可）：脚趾相对脚踝的前后偏移
        if preset_name == "stand":
            if use_smplx:
                front = joints[10][2] - joints[7][2]   # foot vs ankle 的 z 差
                flip = front < 0
                x_sign = -1.0 if flip else 1.0
                print(f"[人体] 朝向探测: 脚尖前后偏移 {front:+.3f} m -> "
                      + ("面向 -z，翻转180°处理" if flip else "面向 +z，无需翻转"))
            else:
                print("[人体] 替身人体按面向 +z 构建，无需翻转")

        # placement 支持 3 元素 [x,y,z] 或 4 元素 [x,y,z,yaw(朝向弧度)]
        placement = list(placements[preset_name])
        target, yaw = placement[:3], (placement[3] if len(placement) > 3 else 0.0)
        verts, joints = _orient(verts, joints, flip, yaw)
        verts, joints = _place(verts, joints, target, preset_name, butt_offset)

        # ---- 诊断输出（验收依据：坐姿应矮于站姿、腿伸向 +z、脚接近地面） ----
        bmin, bmax = verts.min(axis=0), verts.max(axis=0)
        print(f"  [{preset_name}] 顶点 {len(verts)}, 面片 {len(faces)}, "
              f"包围盒 x[{bmin[0]:.2f},{bmax[0]:.2f}] "
              f"y[{bmin[1]:.2f},{bmax[1]:.2f}] z[{bmin[2]:.2f},{bmax[2]:.2f}]")
        if preset_name == "sit" and use_smplx:
            print(f"    [诊断] 膝盖z-骨盆z = {joints[4][2]-joints[0][2]:+.2f} m（应>0，腿伸向前方）")
            print(f"    [诊断] 骨盆高度 = {joints[0][1]:.2f} m（≈座面高0.45+偏移）")
            print(f"    [诊断] 脚踝高度 = {joints[7][1]:.2f} m（接近0=脚踩地面）")

        # ---- 导出 GLB ----
        out_path = p(cfg, f"paths.{out_key[preset_name]}")
        ensure_dir(out_path.parent)
        _export_glb(verts, faces, out_path, node_name=f"person_{preset_name}")
        results[preset_name] = {
            "glb": str(out_path.relative_to(cfg["_root"])) if "_root" in cfg else str(out_path),
            "vertices": int(len(verts)), "faces": int(len(faces)),
            "bbox_min": [round(v, 3) for v in bmin],
            "bbox_max": [round(v, 3) for v in bmax],
            "placement": list(map(float, placements[preset_name])),
        }

    # ---- 元信息 JSON（第3步交互引擎直接复用这些落位） ----
    meta = {"source": "smplx" if use_smplx else "fallback",
            "gender": cfg["person"]["gender"], "poses": results}
    meta_path = p(cfg, "paths.person_meta_json")
    ensure_dir(meta_path.parent)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print(f"[产物] 人体元信息 -> {meta_path}")
    return meta
