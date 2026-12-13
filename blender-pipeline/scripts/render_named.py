import bpy, sys, os, re

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
out_dir, prefix = args[0], args[1]
cams = args[2:]

def safe(s):
    s = re.sub(r"[^0-9A-Za-z_\u4e00-\u9fff-]+", "_", s)
    return re.sub(r"_+", "_", s).strip("_")

sc = bpy.context.scene
for name in cams:
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != 'CAMERA':
        print("SKIP", name)
        continue
    sc.camera = obj
    sc.render.filepath = os.path.join(out_dir, prefix + "_" + safe(name))
    bpy.ops.render.render(write_still=True)
    print("VIEW_RENDERED", prefix, name)
print("VIEWS_DONE")
