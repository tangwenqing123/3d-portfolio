import mathutils.noise as n, inspect
print("DIR", [x for x in dir(n) if not x.startswith("_")])
print("DOC_fractal", n.fractal.__doc__)
print("DOC_noise", n.noise.__doc__)
