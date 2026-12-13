p = "work/patch_05.py"
s = open(p, encoding="utf-8").read()
i0 = s.index("# ================= environment")
i1 = s.index("# ================= materials")
s = s[:i0] + s[i1:]
a = s.index("    ('''    mx.inputs[0].default_value = 0.10")
b = s.index("# ================= lighting")
Q = "'''"
glass = (
    "    (" + Q + "\n    gl.inputs[\"Roughness\"].default_value = 0.04\n" + Q + ",\n"
    "     " + Q + "\n    gl.inputs[\"Roughness\"].default_value = 0.03          # clear glass\n" + Q + "),\n"
    "    (" + Q + "\n    mx.inputs[0].default_value = 0.10\n" + Q + ",\n"
    "     " + Q + "\n    mx.inputs[0].default_value = 0.035\n" + Q + "),\n"
    "])\n\n"
)
s = s[:a] + glass + s[b:]
open(p, "w", encoding="utf-8").write(s)
print("fix ok")
