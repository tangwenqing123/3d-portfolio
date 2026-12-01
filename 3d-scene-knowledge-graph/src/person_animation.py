# -*- coding: utf-8 -*-
"""
人物动画生成（增强功能：让"演员"动起来）
================================================================
原理（为什么这样实现）：
  SMPL-X 本质是"姿态参数 -> 10475 个顶点"的函数。动画 = 姿态参数随
  时间变化 + 逐帧前向计算顶点。每帧相对第0帧的位移导出为 glTF 风格的
  morph targets（形态目标增量），three.js 端只做插值播放——浏览器
  无需骨骼/蒙皮知识，姿态细节（含肌肉鼓起等混合形状）100% 还原。
  代价是体积随帧数增长，因此用 int16 量化（±1m 满量程，精度约 0.03mm）。

四个内置动画（想要新动画就在 ANIMATIONS 里加一个构建函数）：
  walk      原地走路：双腿正弦交替、手臂反摆（循环）
  sit_down  从站立过渡到坐在沙发上（单次播放，末帧与静态 sit 姿态一致）
  wave      右臂抬起步挥手（循环）
  idle      站立呼吸 + 轻微环顾（循环）

产物（web/assets/anims/）：
  <name>.bin     逐帧 [位置增量 | 法线增量]（int16，缩放 1/32767）
  manifest.json  {动画名: {frames, fps, loop, verts, label}}，前端构建播放器用
"""
import json

import numpy as np

from src.utils import ROOT, load_config, p, ensure_dir
from src.person_model import (
    POSE_PRESETS, _load_smplx_body, _auto_arm_down, _forward_pose,
    _detect_facing, _orient, _place,
)

FPS = 30        # 导出帧率
SCALE = 32767   # int16 量化满量程（对应 ±1 米位移）


def _lerp_pose(a, b, s):
    """两个姿态字典逐关节线性插值（未出现的关节按 0 处理）。"""
    out = {}
    for k in set(a) | set(b):
        va = np.array(a.get(k, [0.0, 0.0, 0.0]), float)
        vb = np.array(b.get(k, [0.0, 0.0, 0.0]), float)
        if np.linalg.norm(vb - va) > 1e-9:
            out[k] = list(va + (vb - va) * s)
    return out


def _render_frames(ctx, frames, yaw=0.0):
    """
    批量前向：frames = [(姿态字典, 锚定方式, 目标位置), ...]
    锚定方式 "feet" = 脚底贴地（站/走/挥手/呼吸）；其它 = 骨盆直接定位（坐下）。
    返回每帧的世界坐标 顶点列表 / 法线列表。
    """
    import trimesh
    verts_list, normal_list, joints_list = [], [], []
    for pose, mode, target in frames:
        v, j = _forward_pose(ctx["body"], pose, ctx["x_sign"], ctx["arm_down"])
        v, j = _orient(v, j, ctx["flip"], yaw)
        if mode == "feet":
            v, j = _place(v, j, target, "stand", 0.0)
        else:
            delta = np.asarray(target, float) - j[0]
            v, j = v + delta, j + delta
        verts_list.append(v)
        joints_list.append(j)
        mesh = trimesh.Trimesh(vertices=v, faces=ctx["faces"], process=False)
        normal_list.append(np.asarray(mesh.vertex_normals, float))
    return verts_list, normal_list, joints_list


# ---------------- 四个动画的构建函数：返回 (frames, 是否循环) ----------------

def _anim_walk(ctx):
    """原地走路：髋/膝正弦交替，手臂反摆。36帧 = 1 个步态循环。"""
    zL = ctx["arm_down"]["left_shoulder"]
    zR = ctx["arm_down"]["right_shoulder"]
    frames = []
    for k in range(36):
        t = 2 * np.pi * k / 36
        sw = np.sin(t)
        pose = {
            "left_hip":   [-0.55 * sw, 0.0, 0.04],
            "right_hip":  [0.55 * sw, 0.0, -0.04],
            "left_knee":  [0.18 + 0.60 * max(0.0, np.cos(t)), 0.0, 0.0],
            "right_knee": [0.18 + 0.60 * max(0.0, -np.cos(t)), 0.0, 0.0],
            "left_shoulder":  [0.45 * sw, 0.0, zL],
            "right_shoulder": [-0.45 * sw, 0.0, zR],
            "spine1": [0.03 * np.sin(2 * t), 0.0, 0.0],    # 躯干轻微扭转
        }
        frames.append((pose, "feet", (0.0, 0.0, 0.3)))
    return frames, True


def _anim_sit_down(ctx):
    """从站立到坐上沙发：髋/膝角度与骨盆位置同步插值，末帧 = 静态 sit 姿态。"""
    # 起始：站立在沙发前（脚底锚定），读出此时的骨盆世界坐标作为插值起点
    v0, j0 = _forward_pose(ctx["body"], POSE_PRESETS["stand"],
                           ctx["x_sign"], ctx["arm_down"])
    v0, j0 = _orient(v0, j0, ctx["flip"])
    start_feet = np.array([0.7, 0.0, -1.15])
    delta0 = start_feet - np.array([j0[0][0], v0[:, 1].min(), j0[0][2]])
    p0 = j0[0] + delta0
    end = np.array([0.7, 0.45 + ctx["butt_offset"], -1.45])  # 与静态 sit 完全一致
    frames = [(dict(POSE_PRESETS["stand"]), "pelvis", tuple(p0))]
    for k in range(1, 37):
        s = k / 36
        s = s * s * (3 - 2 * s)                              # smoothstep 缓动
        pose = _lerp_pose(POSE_PRESETS["stand"], POSE_PRESETS["sit"], s)
        frames.append((pose, "pelvis", tuple(p0 + (end - p0) * s)))
    return frames, False


def _anim_wave(ctx):
    """右臂抬起挥手。"""
    zL = ctx["arm_down"]["left_shoulder"]
    frames = []
    for k in range(40):
        t = 2 * np.pi * k / 40
        pose = {
            "right_shoulder": [0.0, 0.0, -1.15],             # 实测：总角度-1.15 = 上举约55°
            "right_elbow":    [0.30, 0.0, 0.45 + 0.40 * np.sin(2 * t)],
            "neck":           [0.0, 0.0, -0.10],             # 头微偏向手臂
            "left_shoulder":  [0.0, 0.0, zL],
        }
        frames.append((pose, "feet", (0.0, 0.0, 0.3)))
    return frames, True


def _anim_idle(ctx):
    """站立呼吸 + 轻微环顾（正弦项保证首尾衔接，可无缝循环）。"""
    zL = ctx["arm_down"]["left_shoulder"]
    zR = ctx["arm_down"]["right_shoulder"]
    frames = []
    for k in range(45):
        t = 2 * np.pi * k / 45
        pose = {
            "spine1": [0.02 * np.sin(t), 0.0, 0.0],
            "spine2": [0.015 * np.sin(t + 1.0), 0.0, 0.0],
            "neck":   [0.0, 0.06 * np.sin(t), 0.0],
            "left_shoulder":  [0.02 * np.sin(t), 0.0, zL],
            "right_shoulder": [-0.02 * np.sin(t), 0.0, zR],
        }
        frames.append((pose, "feet", (0.0, 0.0, 0.3)))
    return frames, True


def _anim_squat(ctx):
    """蹲下再起立（单次）：下蹲时躯干前倾补偿重心（正 x = 前倾）。"""
    # 起始站立帧（脚锚定在原地），读取骨盆世界坐标作为插值基准
    v0, j0 = _forward_pose(ctx["body"], POSE_PRESETS["stand"],
                           ctx["x_sign"], ctx["arm_down"])
    v0, j0 = _orient(v0, j0, ctx["flip"])
    p0 = j0[0] + (np.array([0.0, 0.0, 0.3])
                  - np.array([j0[0][0], v0[:, 1].min(), j0[0][2]]))
    squat_pose = {
        "left_hip":   [-1.55, 0.0, 0.06],
        "right_hip":  [-1.55, 0.0, -0.06],
        "left_knee":  [2.15, 0.0, 0.0],
        "right_knee": [2.15, 0.0, 0.0],
        "spine1": [0.30, 0.0, 0.0],
        "spine2": [0.15, 0.0, 0.0],
    }
    squat_pelvis = p0 + np.array([0.0, -0.62, 0.10])
    frames, n = [], 26
    for k in range(1, n + 1):                       # 下蹲
        s = k / n
        s = s * s * (3 - 2 * s)
        frames.append((_lerp_pose(POSE_PRESETS["stand"], squat_pose, s),
                       "pelvis", tuple(p0 + (squat_pelvis - p0) * s)))
    for k in range(1, n + 1):                       # 起立
        s = k / n
        s = s * s * (3 - 2 * s)
        frames.append((_lerp_pose(squat_pose, POSE_PRESETS["stand"], s),
                       "pelvis", tuple(squat_pelvis + (p0 - squat_pelvis) * s)))
    return frames, False


def _anim_stand_up(ctx):
    """从沙发站起来 = 坐下动画倒放（末帧=站立，与坐姿首帧完全衔接）。"""
    frames, _ = _anim_sit_down(ctx)
    return list(reversed(frames)), False


def _anim_jump(ctx):
    """原地跳两下：下蹲蓄力 -> 腾空收腿（抛物线） -> 落地缓冲。"""
    def _smooth(s):
        return s * s * (3 - 2 * s)

    v0, j0 = _forward_pose(ctx["body"], POSE_PRESETS["stand"],
                           ctx["x_sign"], ctx["arm_down"])
    v0, j0 = _orient(v0, j0, ctx["flip"])
    p0 = j0[0] + (np.array([0.0, 0.0, 0.3])
                  - np.array([j0[0][0], v0[:, 1].min(), j0[0][2]]))
    crouch_pose = {
        "left_hip":   [-0.80, 0.0, 0.05], "right_hip":  [-0.80, 0.0, -0.05],
        "left_knee":  [1.30, 0.0, 0.0],   "right_knee": [1.30, 0.0, 0.0],
        "spine1":     [0.15, 0.0, 0.0],
    }
    air_pose = {
        "left_hip":   [-0.90, 0.0, 0.05], "right_hip":  [-0.90, 0.0, -0.05],
        "left_knee":  [1.60, 0.0, 0.0],   "right_knee": [1.60, 0.0, 0.0],
    }
    crouch_p = p0 + np.array([0.0, -0.25, 0.0])
    stand = POSE_PRESETS["stand"]
    frames = []

    def one_hop():
        for k in range(1, 9):                        # 蓄力下蹲
            s = _smooth(k / 8)
            frames.append((_lerp_pose(stand, crouch_pose, s),
                           "pelvis", tuple(p0 + (crouch_p - p0) * s)))
        for k in range(1, 13):                       # 腾空：抛物线 + 快速收腿
            s = k / 12
            y = 0.35 * 4 * s * (1 - s)               # 跳起峰值约 0.35m
            pose = _lerp_pose(crouch_pose, air_pose, min(1.0, s * 3))
            frames.append((pose, "pelvis",
                           tuple(crouch_p + np.array([0.0, 0.25 + y, 0.0]))))
        for k in range(1, 11):                       # 落地缓冲回站立
            s = _smooth(k / 10)
            frames.append((_lerp_pose(crouch_pose, stand, s),
                           "pelvis", tuple(crouch_p + (p0 - crouch_p) * s)))

    one_hop()
    one_hop()
    return frames, False


ANIMATIONS = {
    "walk":     (_anim_walk, "原地走路"),
    "sit_down": (_anim_sit_down, "坐到沙发上"),
    "stand_up": (_anim_stand_up, "从沙发起身"),
    "wave":     (_anim_wave, "挥手"),
    "squat":    (_anim_squat, "蹲下起立"),
    "jump":     (_anim_jump, "跳跃"),
    "idle":     (_anim_idle, "呼吸待机"),
}


# ---------------- AMASS 动捕数据集导入（11,000+ 段真实动作） ----------------

def _frame_normal(v, faces):
    """numpy 直接计算顶点法线（绕开 trimesh 缓存对象，省内存省时间）。"""
    fn = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, faces[:, k], fn)
    norm = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.maximum(norm, 1e-12)


def _quant(x, scale):
    """float 数组 -> int16 量化块（约 125KB/帧，大幅降低内存占用）。"""
    return (np.clip(x, -scale, scale) / scale * 32767).astype("<i2")


def _import_amass(cfg, body, manifest):
    """
    把 data/raw/amass/ 下的 AMASS 动作(.npz)批量转成网页动画。
    兼容两种格式：新版 SMPL-X N（root_orient/pose_body/mocap_frame_rate）
    与老版 SMPL+H（poses/mocap_framerate）——两者姿态布局都是
    [全局3 | 身体63 | ...]，切片方式相同。

    断点续转：已存在 .bin 的动作沿用旧 manifest 记录直接跳过，
    每次重跑只转换缺的部分；amass_max_files=0 表示一次转完全部。

    内存策略（重要）：逐帧处理，每帧算完立即量化为 int16 小块（~125KB）
    再丢掉 float64 大数组，绝不满积——否则几十帧 x 10475顶点的
    float64 数组 + trimesh 缓存会把内存吃光。
    """
    import torch
    import gc
    amass_root = ROOT / "data" / "raw" / "amass"
    if not amass_root.exists():
        return
    npzs = sorted(amass_root.rglob("*.npz"))
    if not npzs:
        print("  [AMASS] data/raw/amass 下没有 .npz 文件")
        return
    scale = 4.0                                   # 量化满量程 ±4 米
    anim_dir = ensure_dir(p(cfg, "paths.anim_dir"))
    # 断点续转：读旧 manifest，已有 .bin 的动作直接沿用上次记录
    old_manifest = {}
    mf = anim_dir / "manifest.json"
    if mf.exists():
        try:
            old_manifest = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            old_manifest = {}
    todo = []
    for npz_path in npzs:
        name = npz_path.stem.replace(" ", "_")[:40]
        if (anim_dir / f"{name}.bin").exists() and name in old_manifest:
            manifest[name] = old_manifest[name]   # 沿用上次转换结果
        else:
            todo.append((npz_path, name))
    carried = len(npzs) - len(todo)
    max_files = cfg.get("animation", {}).get("amass_max_files", 30) or None
    if max_files is not None and len(todo) > max_files:
        todo = todo[:max_files]
    print(f"  [AMASS] 共 {len(npzs)} 个动作：沿用 {carried} 个已转换，"
          f"本次转换 {len(todo)} 个")
    faces = np.asarray(body.faces)
    done = 0
    for npz_path, name in todo:
        try:
            d = np.load(npz_path, allow_pickle=True)
            poses = np.asarray(d["poses"], np.float32)
            trans = np.asarray(d["trans"], np.float32)
            trans = trans - trans[0:1]            # 轨迹平移到起点，防超量化范围
            # 坐标系转换：这批 SMPL-X N 数据是 Z-up 世界（站立时骨盆 z≈1m），
            # 需转到我们管线约定的 Y-up。水平轨迹: (x,y,z)->(x,z,-y)；
            # 根节点全局朝向左乘 R_x(-90°)（本征关节角保持不变，仅重定向根系）。
            from scipy.spatial.transform import Rotation as _Rot
            _A = _Rot.from_euler("x", -np.pi / 2)
            poses[:, 0:3] = (_A * _Rot.from_rotvec(poses[:, 0:3])).as_rotvec()
            trans = np.stack([trans[:, 0], trans[:, 2], -trans[:, 1]], axis=1)
            fr_key = ("mocap_frame_rate" if "mocap_frame_rate" in d
                      else "mocap_framerate")
            fr = float(d[fr_key])
            betas = np.asarray(d["betas"], np.float32).reshape(-1)[:10]
            n_frames = min(180, int(len(poses) / fr * FPS) + 1)  # 最多6秒@30fps
            idx = np.unique(np.linspace(0, len(poses) - 1, n_frames).astype(int))
            blocks, v0, n0 = [], None, None
            for i in idx:
                out = body(return_verts=True,
                           global_orient=torch.from_numpy(
                               poses[i, 0:3].reshape(1, 3)),
                           body_pose=torch.from_numpy(
                               poses[i, 3:66].reshape(1, 63)),
                           betas=torch.from_numpy(betas.reshape(1, -1)))
                v = out.vertices[0].detach().cpu().numpy().astype(np.float32)
                j = out.joints[0].detach().cpu().numpy().astype(np.float32)
                v, _ = _place(v, j, (float(trans[i, 0]), 0.0, float(trans[i, 2])),
                              "stand", 0.0)
                n = _frame_normal(v, faces)
                if v0 is None:                    # 第0帧：存绝对值作为网格基础
                    v0, n0 = v, n
                    blocks.append(_quant(v0, scale))
                    blocks.append(_quant(n0, scale))
                else:                             # 第1帧起：相对第0帧的增量
                    blocks.append(_quant(v - v0, scale))
                    blocks.append(_quant(n - n0, scale))
                del out, v, n
            data = np.concatenate(blocks).tobytes()
            (anim_dir / f"{name}.bin").write_bytes(data)
            manifest[name] = {"frames": len(idx), "fps": FPS, "loop": True,
                              "verts": int(len(v0)), "label": name,
                              "scale": scale, "bytes": len(data)}
            done += 1
            del blocks, data
            gc.collect()
            print(f"    [AMASS] {name}: {len(idx)} 帧 <- {npz_path.name}")
        except Exception as e:
            gc.collect()
            print(f"    [AMASS] 跳过 {npz_path.name}: {type(e).__name__}: {e}")
    print(f"  [AMASS] 完成 {done} 段真实动捕动画的转换")


def _export_anim(cfg, name, verts_list, normal_list, loop, manifest):
    """
    导出单个动画（int16 量化，布局如下）：
      [第0帧绝对位置 | 第0帧绝对法线 | 逐帧(位置增量 | 法线增量)]
    第0帧的绝对值作为前端网格的基础属性；第1帧起为相对第0帧的增量
    （与 glTF morph targets 的相对约定一致）。量化满量程 ±scale 米，
    精度约 0.1mm，对房间尺度的动画绰绰有余。
    """
    v0, n0 = verts_list[0], normal_list[0]
    scale = 4.0                                   # ±4 米满量程（覆盖房间尺度）
    blocks = [v0.copy(), n0.copy()]               # 第0帧：绝对值
    for v, n in zip(verts_list[1:], normal_list[1:]):
        blocks.append(np.clip(v - v0, -scale, scale))   # 位置增量
        blocks.append(np.clip(n - n0, -1, 1))           # 法线增量
    data = (np.concatenate(blocks) / scale * 32767).astype("<i2")
    anim_dir = ensure_dir(p(cfg, "paths.anim_dir"))
    (anim_dir / f"{name}.bin").write_bytes(data.tobytes())
    manifest[name] = {"frames": len(verts_list), "fps": FPS,
                      "loop": bool(loop), "verts": int(len(v0)),
                      "label": ANIMATIONS[name][1], "scale": scale,
                      "bytes": int(data.nbytes)}


def run(cfg=None):
    """动画生成主流程：4 个动画 -> web/assets/anims/*.bin + manifest.json。"""
    cfg = cfg or load_config()
    try:
        body = _load_smplx_body(cfg)
    except Exception as e:
        print(f"[动画] SMPL-X 不可用（{e}），程序替身不支持姿态插值，跳过动画生成")
        return None

    arm_down = _auto_arm_down(body)
    flip, x_sign, front = _detect_facing(body, arm_down)
    ctx = {"body": body, "arm_down": arm_down, "x_sign": x_sign, "flip": flip,
           "faces": np.asarray(body.faces),
           "butt_offset": cfg["person"].get("butt_offset_m", 0.07)}
    print(f"[动画] 朝向偏移 {front:+.3f} (flip={flip}) | 双臂下垂解: {arm_down}")

    manifest = {}
    for name, (builder, label) in ANIMATIONS.items():
        frames, loop = builder(ctx)
        verts_list, normal_list, _ = _render_frames(ctx, frames)
        _export_anim(cfg, name, verts_list, normal_list, loop, manifest)
        del verts_list, normal_list
        print(f"  [{name}] {label}: {len(frames)} 帧 @ {FPS}fps, "
              f"{manifest[name]['bytes'] / 1e6:.1f} MB, 循环={loop}")

    # ---- AMASS 真实动捕导入（注册下载数据后自动生效） ----
    import gc
    gc.collect()
    _import_amass(cfg, body, manifest)
    gc.collect()

    # ---- 自检诊断 1：wave 中段手腕应高于肩膀（手臂确实举起来了） ----
    wave_frames, _ = _anim_wave(ctx)
    _, _, js = _render_frames(ctx, wave_frames[18:19])
    wr, sh = js[0][21], js[0][17]        # right_wrist / right_shoulder 关节
    print(f"  [诊断] wave 手腕高度 {wr[1]:.2f}m vs 肩膀 {sh[1]:.2f}m -> "
          + ("OK，手臂已举起" if wr[1] > sh[1] else "警告：手臂未举起，需调肩关节角度"))
    # ---- 自检诊断 2：sit_down 末帧高度应与静态坐姿一致（保证无缝衔接） ----
    sit_frames, _ = _anim_sit_down(ctx)
    vs_end, _, _ = _render_frames(ctx, sit_frames[-1:])
    h = vs_end[0].max(axis=0) - vs_end[0].min(axis=0)
    print(f"  [诊断] sit_down 末帧高度 {h[1]:.2f}m（静态坐姿为 1.34m 上下）")

    out = p(cfg, "paths.anim_dir") / "manifest.json"
    ensure_dir(out.parent)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"[产物] 动画清单 -> {out}")
    return manifest
