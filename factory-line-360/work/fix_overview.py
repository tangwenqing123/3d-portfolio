import os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

sc = bpy.context.scene
cam = bpy.data.objects.get("CAM_View_Overview")
if cam:
    cam.location = (0.0, -17.8, 5.6)
    d = Vector((0.0, 3.0, 1.2)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 20.0
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 128
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.filepath = 'C:/Users/25714/Desktop/3D项目/factory-line-360/output/renders/views/view_overview.png'
bpy.ops.render.render(write_still=True)
sc.camera = bpy.data.objects['CAM_Hero']
sc.render.resolution_x = 1920
sc.render.resolution_y = 1280
sc.render.filepath = '//renders/final.png'
C.save_blend('C:/Users/25714/Desktop/3D项目/factory-line-360/output/final.blend')
print('OVERVIEW_FIXED')
