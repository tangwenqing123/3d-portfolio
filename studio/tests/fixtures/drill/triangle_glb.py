"""最小合法 GLB 生成器：单三角 + glTF PBR 材质，零第三方依赖。

用途：studio 端到端演练的机械可验证产物（tris=1，预算槽 tris_background）。

运行：
    python -I studio/tests/fixtures/drill/triangle_glb.py --output <drill.glb>

stdout 输出 JSON 摘要（path/bytes/tris/bbox/node/material/glb_valid），供 evidence 存档。
"""

import argparse
import json
import struct
import sys
from pathlib import Path

POSITIONS = struct.pack("<9f", -1.0, -1.0, 0.0, 1.0, -1.0, 0.0, 0.0, 1.0, 0.0)
INDICES = struct.pack("<3H", 0, 1, 2)
BIN_BYTES = POSITIONS + INDICES


def _document() -> dict:
    return {
        "asset": {"version": "2.0", "generator": "studio drill triangle_glb.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "mat_drill__triangle", "mesh": 0}],
        "meshes": [
            {
                "name": "mat_drill__triangle",
                "primitives": [
                    {"attributes": {"POSITION": 0}, "indices": 1, "material": 0}
                ],
            }
        ],
        "materials": [
            {
                "name": "mat_drill",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.2, 0.55, 0.95, 1.0],
                    "metallicFactor": 0.2,
                    "roughnessFactor": 0.6,
                },
            }
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": 3,
                "type": "VEC3",
                "min": [-1.0, -1.0, 0.0],
                "max": [1.0, 1.0, 0.0],
            },
            {
                "bufferView": 1,
                "componentType": 5123,
                "count": 3,
                "type": "SCALAR",
                "min": [0],
                "max": [2],
            },
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(POSITIONS), "target": 34962},
            {"buffer": 0, "byteOffset": len(POSITIONS), "byteLength": len(INDICES), "target": 34963},
        ],
        "buffers": [{"byteLength": len(BIN_BYTES)}],
    }


def build_glb() -> bytes:
    json_bytes = json.dumps(_document(), separators=(",", ":")).encode("utf-8")
    json_chunk = json_bytes + b" " * ((4 - len(json_bytes) % 4) % 4)
    bin_chunk = BIN_BYTES + b"\x00" * ((4 - len(BIN_BYTES) % 4) % 4)
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    header = struct.pack("<4sII", b"glTF", 2, total)
    chunk_json = struct.pack("<I4s", len(json_chunk), b"JSON") + json_chunk
    chunk_bin = struct.pack("<I4s", len(bin_chunk), b"BIN\x00") + bin_chunk
    return header + chunk_json + chunk_bin


def verify_glb(data: bytes) -> dict:
    magic, version, length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ValueError("GLB header 不合法")
    json_length, json_type = struct.unpack("<I4s", data[12:20])
    if json_type != b"JSON":
        raise ValueError("缺少 JSON chunk")
    document = json.loads(data[20 : 20 + json_length].decode("utf-8"))
    position_accessor = document["accessors"][0]
    tris = document["accessors"][1]["count"] // 3
    return {
        "bytes": len(data),
        "tris": tris,
        "vertices": position_accessor["count"],
        "bbox": [position_accessor["min"], position_accessor["max"]],
        "node": document["nodes"][0]["name"],
        "material": document["materials"][0]["name"],
        "base_color": document["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"],
        "glb_valid": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成最小合法单三角 GLB")
    parser.add_argument("--output", required=True, help="输出 .glb 路径")
    args = parser.parse_args(argv)

    data = build_glb()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

    summary = verify_glb(path.read_bytes())
    summary["path"] = path.as_posix()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
