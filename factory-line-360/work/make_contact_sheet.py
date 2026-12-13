"""Stitch the review views into one labelled contact sheet."""
import os
from PIL import Image, ImageDraw

ROOT = "C:/Users/25714/Desktop/3D项目/factory-line-360/output/renders"
views = [
    ("view_overview.png", "OVERVIEW"),
    ("view_assembly.png", "ASSEMBLY LINE"),
    ("view_cnc.png", "CNC CELL"),
    ("view_robot.png", "ROBOT CELL"),
    ("view_storage.png", "STORAGE"),
    ("view_logistics.png", "LOGISTICS"),
    ("view_inspection.png", "INSPECTION"),
    ("view_north.png", "KPI / NORTH"),
]
imgs = []
for fn, label in views:
    p = os.path.join(ROOT, "views", fn)
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGB")
    im = im.resize((960, 540), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 250, 34), fill=(8, 20, 34))
    d.text((12, 10), label, fill=(210, 230, 255))
    imgs.append(im)
if not imgs:
    raise SystemExit("no view renders found")
cols = 2
rows = (len(imgs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 960 + 24, rows * 540 + 24 * (rows + 1)), (12, 16, 22))
for i, im in enumerate(imgs):
    x = 12 + (i % cols) * (960 + 0)
    y = 12 + (i // cols) * (540 + 24)
    sheet.paste(im, (x + (i % cols) * 12, y))
out = os.path.join(ROOT, "contact_sheet.png")
sheet.save(out, quality=95)
print("SHEET", out, sheet.size)
