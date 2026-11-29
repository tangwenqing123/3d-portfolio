#!/usr/bin/env python
"""
传感器基线生成器 — 产出 assets/sensors.json（数字孪生模拟数据基线）

结构: {version:1, hotThreshold:70, parts:[{id, baseTemp, tempAmp, tempPeriod, vibBase, vibSpike}]}
字段与 assets/parts.json 的 parts[].id 对齐；同 id 同种子（random.Random(id)）→ 输出确定性。

用法:
  python -I generate_sensors.py            # 生成/覆盖 sensors.json
  python -I generate_sensors.py --check    # 校验现有 sensors.json（验收复跑）
"""
import argparse
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
PARTS_JSON = HERE.parent / "assets" / "parts.json"
SENSORS_JSON = HERE.parent / "assets" / "sensors.json"

HOT_THRESHOLD = 70  # 过热线（°C），设计文档定值


def check(path, parts_ids):
    """校验 sensors.json 与 parts.json 对齐且字段在约束范围内。返回 (ok, 消息列表)。"""
    msgs = []
    if not path.exists():
        return False, ["sensors.json 不存在"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return False, [f"JSON 解析失败: {e}"]
    if data.get("hotThreshold") != HOT_THRESHOLD:
        msgs.append(f"hotThreshold 应为 {HOT_THRESHOLD}，实际 {data.get('hotThreshold')}")
    parts = data.get("parts")
    if not isinstance(parts, list):
        return False, msgs + ["parts 缺失或不是列表"]
    ids = [p.get("id") for p in parts]
    if sorted(ids) != sorted(parts_ids):
        msgs.append(f"id 集合不一致: 多余 {set(ids)-set(parts_ids)} 缺失 {set(parts_ids)-set(ids)}")
    ranges = {"baseTemp": (38, 55), "tempAmp": (3, 8), "vibBase": (1.0, 3.5), "vibSpike": (6, 10)}
    for p in parts:
        for k, (lo, hi) in ranges.items():
            v = p.get(k)
            if not isinstance(v, (int, float)) or not (lo <= v <= hi):
                msgs.append(f"{p.get('id')}.{k}={v} 超出 [{lo},{hi}]")
        if not isinstance(p.get("tempPeriod"), (int, float)) or p.get("tempPeriod", 0) <= 0:
            msgs.append(f"{p.get('id')}.tempPeriod 必须为正数")
    return not msgs, msgs


def generate():
    """按 parts.json 生成传感器基线；random.Random(id) 保证同 id 确定性输出。"""
    parts = json.loads(PARTS_JSON.read_text(encoding="utf-8"))["parts"]
    out = []
    for p in parts:
        rng = random.Random(p["id"])
        out.append({
            "id": p["id"],
            "baseTemp": round(rng.uniform(38, 55), 1),        # 基线温度: 预警可达但基线不过热
            "tempAmp": round(rng.uniform(3, 8), 2),           # 温度漂移幅值 (°C)
            "tempPeriod": round(rng.uniform(25, 45), 1),      # 漂移周期 (s)
            "vibBase": round(rng.uniform(1.0, 3.5), 2),       # 振动基线 (mm/s)
            "vibSpike": round(rng.uniform(6, 10), 2),         # 故障时振动飙升峰值 (mm/s)
        })
    return {"version": 1, "hotThreshold": HOT_THRESHOLD, "parts": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    parts_ids = [p["id"] for p in json.loads(PARTS_JSON.read_text(encoding="utf-8"))["parts"]]
    if a.check:
        ok, msgs = check(SENSORS_JSON, parts_ids)
        for m in msgs:
            print("[FAIL]", m)
        print("[check] sensors.json:", "PASS" if ok else f"FAIL ({len(msgs)} 项)")
        sys.exit(0 if ok else 1)
    SENSORS_JSON.write_text(
        json.dumps(generate(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"生成完成: {SENSORS_JSON} ({len(parts_ids)} 件)")
    ok, msgs = check(SENSORS_JSON, parts_ids)
    if not ok:
        for m in msgs:
            print("[FAIL]", m)
        sys.exit(1)
    print("[self-check] PASS")


if __name__ == "__main__":
    main()
