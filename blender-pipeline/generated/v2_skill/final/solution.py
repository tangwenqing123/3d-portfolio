# -*- coding: utf-8 -*-
"""Blender 5.0 侧的场景构建器。由 bpipeline 以无头模式调用：

blender -b --factory-startup --python blender_build.py -- spec.json out.blend
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

SPEC = {'task_id': '7713887747685846825',
 'title': '废墟图书馆 v2（skill-driven）',
 'ground_z': 0.02,
 'style': 'low_poly_stylized_diorama',
 'requirements': {'features': ['stone_wall',
                               'stone_floor',
                               'gothic_window',
                               'stained_glass',
                               'bookshelf',
                               'book',
                               'vine',
                               'thorn',
                               'flower',
                               'caustic',
                               'fallen_wood',
                               'globe',
                               'chest',
                               'moss']},
 'materials': [{'name': 'stone_base',
                'base_color': [0.17, 0.17, 0.18, 1],
                'roughness': 0.85,
                'noise': {'scale': 4.5, 'strength': 0.35},
                'color_noise': {'dark': [0.055, 0.055, 0.065, 1], 'light': [0.2, 0.19, 0.18, 1], 'scale': 4.5}},
               {'name': 'stone_dark',
                'base_color': [0.075, 0.08, 0.09, 1],
                'roughness': 0.9,
                'noise': {'scale': 6.0, 'strength': 0.35},
                'color_noise': {'dark': [0.025, 0.03, 0.04, 1], 'light': [0.135, 0.14, 0.155, 1], 'scale': 6.0}},
               {'name': 'stone_slab',
                'base_color': [0.21, 0.21, 0.22, 1],
                'roughness': 0.9,
                'noise': {'scale': 5.0, 'strength': 0.35},
                'color_noise': {'dark': [0.065, 0.065, 0.075, 1], 'light': [0.24, 0.23, 0.21, 1], 'scale': 5.0}},
               {'name': 'stone_trim',
                'base_color': [0.21, 0.2, 0.19, 1],
                'roughness': 0.85,
                'noise': {'scale': 6.0, 'strength': 0.35},
                'color_noise': {'dark': [0.055, 0.055, 0.05, 1], 'light': [0.24, 0.22, 0.2, 1], 'scale': 6.0}},
               {'name': 'wood',
                'base_color': [0.29, 0.13, 0.055, 1],
                'roughness': 0.72,
                'noise': {'scale': 4.0, 'strength': 0.35},
                'color_noise': {'dark': [0.14, 0.055, 0.018, 1], 'light': [0.4, 0.19, 0.075, 1], 'scale': 4.0}},
               {'name': 'wood_dark',
                'base_color': [0.14, 0.065, 0.035, 1],
                'roughness': 0.8,
                'noise': {'scale': 5.0, 'strength': 0.35},
                'color_noise': {'dark': [0.05, 0.025, 0.012, 1], 'light': [0.24, 0.1, 0.04, 1], 'scale': 5.0}},
               {'name': 'moss',
                'base_color': [0.055, 0.2, 0.06, 1],
                'roughness': 0.95,
                'color_noise': {'dark': [0.025, 0.1, 0.025, 1], 'light': [0.16, 0.38, 0.11, 1], 'scale': 7.0},
                'noise': {'scale': 7.0, 'strength': 0.35}},
               {'name': 'grass', 'base_color': [0.1, 0.34, 0.1, 1], 'roughness': 0.9},
               {'name': 'vine',
                'base_color': [0.07, 0.22, 0.07, 1],
                'roughness': 0.85,
                'color_noise': {'dark': [0.035, 0.13, 0.035, 1], 'light': [0.14, 0.32, 0.1, 1], 'scale': 6.0},
                'noise': {'scale': 6.0, 'strength': 0.35}},
               {'name': 'leaf',
                'base_color': [0.12, 0.4, 0.13, 1],
                'roughness': 0.8,
                'color_noise': {'dark': [0.04, 0.18, 0.04, 1], 'light': [0.24, 0.56, 0.16, 1], 'scale': 8.0},
                'noise': {'scale': 8.0, 'strength': 0.35}},
               {'name': 'thorn',
                'base_color': [0.26, 0.1, 0.06, 1],
                'roughness': 0.8,
                'color_noise': {'dark': [0.16, 0.05, 0.03, 1], 'light': [0.38, 0.14, 0.07, 1], 'scale': 6.0},
                'noise': {'scale': 6.0, 'strength': 0.35}},
               {'name': 'flower_red',
                'base_color': [0.62, 0.045, 0.05, 1],
                'roughness': 0.6,
                'emission': [0.35, 0.02, 0.02, 1],
                'emission_strength': 0.25},
               {'name': 'flower_white', 'base_color': [0.9, 0.86, 0.78, 1], 'roughness': 0.6},
               {'name': 'book_red', 'base_color': [0.45, 0.06, 0.05, 1], 'roughness': 0.7},
               {'name': 'book_blue', 'base_color': [0.06, 0.12, 0.38, 1], 'roughness': 0.7},
               {'name': 'book_green', 'base_color': [0.08, 0.25, 0.12, 1], 'roughness': 0.7},
               {'name': 'book_yellow', 'base_color': [0.62, 0.45, 0.08, 1], 'roughness': 0.7},
               {'name': 'book_brown', 'base_color': [0.28, 0.15, 0.08, 1], 'roughness': 0.7},
               {'name': 'book_cream', 'base_color': [0.72, 0.62, 0.42, 1], 'roughness': 0.7},
               {'name': 'paper', 'base_color': [0.86, 0.82, 0.7, 1], 'roughness': 0.8},
               {'name': 'globe', 'base_color': [0.1, 0.26, 0.42, 1], 'roughness': 0.4, 'metallic': 0.25},
               {'name': 'metal', 'base_color': [0.3, 0.28, 0.22, 1], 'roughness': 0.4, 'metallic': 0.8},
               {'name': 'glass_red',
                'base_color': [0.95, 0.1, 0.08, 1],
                'roughness': 0.25,
                'emission': [1.0, 0.08, 0.05, 1],
                'emission_strength': 0.55},
               {'name': 'glass_yellow',
                'base_color': [0.98, 0.78, 0.12, 1],
                'roughness': 0.25,
                'emission': [1.0, 0.75, 0.08, 1],
                'emission_strength': 0.7},
               {'name': 'glass_green',
                'base_color': [0.2, 0.78, 0.28, 1],
                'roughness': 0.25,
                'emission': [0.15, 0.9, 0.25, 1],
                'emission_strength': 0.55},
               {'name': 'glass_blue',
                'base_color': [0.16, 0.38, 0.92, 1],
                'roughness': 0.25,
                'emission': [0.12, 0.35, 1.0, 1],
                'emission_strength': 0.6},
               {'name': 'glass_amber',
                'base_color': [0.95, 0.45, 0.1, 1],
                'roughness': 0.25,
                'emission': [1.0, 0.4, 0.05, 1],
                'emission_strength': 0.6},
               {'name': 'caustic_red',
                'base_color': [1.0, 0.06, 0.04, 1],
                'roughness': 0.5,
                'emission': [1.0, 0.04, 0.02, 1],
                'emission_strength': 1.5,
                'alpha': 0.45},
               {'name': 'caustic_yellow',
                'base_color': [1.0, 0.72, 0.05, 1],
                'roughness': 0.5,
                'emission': [1.0, 0.65, 0.02, 1],
                'emission_strength': 1.5,
                'alpha': 0.45},
               {'name': 'caustic_green',
                'base_color': [0.12, 0.85, 0.18, 1],
                'roughness': 0.5,
                'emission': [0.1, 0.95, 0.15, 1],
                'emission_strength': 1.5,
                'alpha': 0.45},
               {'name': 'caustic_blue',
                'base_color': [0.08, 0.28, 1.0, 1],
                'roughness': 0.5,
                'emission': [0.05, 0.2, 1.0, 1],
                'emission_strength': 1.5,
                'alpha': 0.45}],
 'entities': [{'id': 'platform',
               'type': 'rock_cluster',
               'location': [0, 0, -0.42],
               'params': {'radius': 4.8, 'count': 30, 'seed': 31, 'height': 0.0},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'platform_base',
               'type': 'box',
               'location': [0, 0, -0.48],
               'params': {'size': [9.6, 7.0, 0.7]},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'rim_left',
               'type': 'rock_cluster',
               'location': [-4.4, -1.4, -0.25],
               'params': {'radius': 1.6, 'inner': 1.0, 'count': 18, 'ring': True, 'ratio': 0.95, 'seed': 37},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'rim_right',
               'type': 'rock_cluster',
               'location': [4.4, -1.4, -0.25],
               'params': {'radius': 1.6, 'inner': 1.0, 'count': 18, 'ring': True, 'ratio': 0.95, 'seed': 38},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'rim_back',
               'type': 'rock_cluster',
               'location': [0.0, 3.1, -0.25],
               'params': {'radius': 2.4, 'inner': 1.6, 'count': 20, 'ring': True, 'ratio': 0.55, 'seed': 39},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'rim_front',
               'type': 'rock_cluster',
               'location': [0.0, -3.1, -0.25],
               'params': {'radius': 2.6, 'inner': 1.7, 'count': 20, 'ring': True, 'ratio': 0.55, 'seed': 40},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'platform_top',
               'type': 'box',
               'location': [0, 0, -0.1],
               'params': {'size': [9.2, 6.6, 0.22]},
               'material': 'stone_base',
               'feature': 'stone_floor'},
              {'id': 'floor',
               'type': 'slab_patch',
               'location': [0, 0, 0.0],
               'params': {'area': [8.2, 5.6], 'count': 46, 'seed': 22},
               'material': 'stone_slab',
               'feature': 'stone_floor',
               'grounded': True},
              {'id': 'floor_front',
               'type': 'slab_patch',
               'location': [-0.4, -1.5, 0.03],
               'params': {'area': [5.6, 2.2], 'count': 18, 'seed': 23},
               'material': 'stone_slab',
               'feature': 'stone_floor',
               'grounded': True},
              {'id': 'shelf',
               'type': 'bookshelf',
               'location': [-1.55, 0.05, 0.0],
               'params': {'width': 2.2,
                          'height': 2.7,
                          'depth': 0.75,
                          'seed': 12,
                          'book_materials': ['book_red',
                                             'book_blue',
                                             'book_green',
                                             'book_yellow',
                                             'book_brown',
                                             'book_cream']},
               'material': 'wood',
               'feature': 'bookshelf',
               'grounded': True,
               'subject': True},
              {'id': 'wall_behind_shelf',
               'type': 'wall_patch',
               'location': [-1.4, 1.15, 0.0],
               'params': {'width': 4.2,
                          'height': 3.4,
                          'depth': 0.45,
                          'layers': 8,
                          'block': 0.5,
                          'seed': 32,
                          'ruined': 0.15},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'wall_left',
               'type': 'wall_patch',
               'location': [-3.8, 0.35, 0.0],
               'params': {'width': 2.2,
                          'height': 2.4,
                          'depth': 0.4,
                          'layers': 6,
                          'block': 0.45,
                          'seed': 33,
                          'ruined': 0.18},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'window',
               'type': 'arch_frame',
               'location': [2.25, 0.86, 0.18],
               'params': {'width': 2.5, 'height': 4.7, 'thickness': 0.35, 'depth': 0.5, 'spring': 0.55, 'seed': 1},
               'material': 'stone_trim',
               'feature': 'gothic_window',
               'subject': True},
              {'id': 'window_glass',
               'type': 'arch_glass',
               'location': [2.25, 0.86, 0.3],
               'params': {'width': 2.12,
                          'height': 4.2,
                          'rows': 16,
                          'cols': 6,
                          'seed': 17,
                          'offset': 0.12,
                          'glass_materials': ['glass_red', 'glass_yellow', 'glass_green', 'glass_blue', 'glass_amber'],
                          'max_cols': 5,
                          'gap': 0.025},
               'feature': 'stained_glass',
               'subject': True},
              {'id': 'wall_right',
               'type': 'wall_patch',
               'location': [3.95, 0.9, 0.0],
               'params': {'width': 1.5,
                          'height': 4.0,
                          'depth': 0.45,
                          'layers': 9,
                          'block': 0.42,
                          'seed': 34,
                          'ruined': 0.16},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'wall_arch_top',
               'type': 'wall_patch',
               'location': [2.3, 0.9, 4.55],
               'params': {'width': 3.2,
                          'height': 0.65,
                          'depth': 0.45,
                          'layers': 2,
                          'block': 0.45,
                          'seed': 35,
                          'ruined': 0.1},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'sill_rocks',
               'type': 'rock_cluster',
               'location': [2.25, 0.4, 0.0],
               'params': {'radius': 1.5, 'count': 10, 'seed': 36, 'height': 0.2},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'globe',
               'type': 'globe',
               'location': [-3.0, -0.15, 0.0],
               'params': {'radius': 0.33, 'metal_material': 'metal'},
               'material': 'globe',
               'feature': 'globe',
               'grounded': True},
              {'id': 'chest_body',
               'type': 'box',
               'location': [2.85, -1.35, 0.22],
               'rotation': [0, 0, -0.28],
               'params': {'size': [1.15, 0.58, 0.42], 'bevel': 0.03},
               'material': 'wood_dark',
               'feature': 'chest'},
              {'id': 'chest_lid',
               'type': 'box',
               'location': [3.02, -1.62, 0.48],
               'rotation': [0.42, 0, -0.28],
               'params': {'size': [1.12, 0.5, 0.1], 'bevel': 0.025},
               'material': 'wood_dark',
               'feature': 'chest'},
              {'id': 'chest_band',
               'type': 'box',
               'location': [2.85, -1.35, 0.43],
               'rotation': [0, 0, -0.28],
               'params': {'size': [1.18, 0.6, 0.04], 'bevel': 0.012},
               'material': 'metal',
               'feature': 'chest'},
              {'id': 'beam_left',
               'type': 'box',
               'location': [-3.35, -0.95, 0.12],
               'rotation': [0, 0, 0.35],
               'params': {'size': [1.55, 0.18, 0.16], 'bevel': 0.02},
               'material': 'wood_dark',
               'feature': 'fallen_wood',
               'grounded': True},
              {'id': 'beam_left2',
               'type': 'box',
               'location': [-2.65, -1.55, 0.1],
               'rotation': [0, 0, -0.6],
               'params': {'size': [1.3, 0.15, 0.13], 'bevel': 0.02},
               'material': 'wood_dark',
               'feature': 'fallen_wood',
               'grounded': True},
              {'id': 'book_floor_0',
               'type': 'box',
               'location': [1.036560790747303, -2.0399741874655994, 0.09],
               'rotation': [0, 0, 0.8635920596790345],
               'params': {'size': [0.2512495033408352, 0.23364712141640126, 0.055], 'bevel': 0.006},
               'material': 'book_cream',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_1',
               'type': 'box',
               'location': [1.6440064680060553, -0.7911203190039606, 0.09],
               'rotation': [0, 0, 1.8541464890899846],
               'params': {'size': [0.2244495751274497, 0.16936952398615926, 0.055], 'bevel': 0.006},
               'material': 'book_blue',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_2',
               'type': 'box',
               'location': [0.23213172862017473, -2.036313672758727, 0.09],
               'rotation': [0, 0, 0.6243502231560762],
               'params': {'size': [0.31098382128913327, 0.2144941480603217, 0.055], 'bevel': 0.006},
               'material': 'book_blue',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_3',
               'type': 'box',
               'location': [-0.10474572229687817, -1.4323423002464097, 0.09],
               'rotation': [0, 0, 2.7296030072898128],
               'params': {'size': [0.3262330313981674, 0.175965931637689, 0.055], 'bevel': 0.006},
               'material': 'book_yellow',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_4',
               'type': 'box',
               'location': [-0.7584969008920486, -1.7268492004517244, 0.09],
               'rotation': [0, 0, 3.005649046729293],
               'params': {'size': [0.26712323631576773, 0.1692745843380148, 0.055], 'bevel': 0.006},
               'material': 'book_red',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_5',
               'type': 'box',
               'location': [-0.6461237170922294, -1.2745062660504693, 0.09],
               'rotation': [0, 0, 0.830595523077121],
               'params': {'size': [0.22608306200923362, 0.20594248796718426, 0.055], 'bevel': 0.006},
               'material': 'book_red',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_6',
               'type': 'box',
               'location': [3.0386945838762243, -1.1915174946999518, 0.09],
               'rotation': [0, 0, 1.733407582197933],
               'params': {'size': [0.33611665299541926, 0.2218519752364246, 0.055], 'bevel': 0.006},
               'material': 'book_green',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_7',
               'type': 'box',
               'location': [0.6641128715405724, -0.4090275930841838, 0.09],
               'rotation': [0, 0, 0.14388856467877936],
               'params': {'size': [0.25190575859121656, 0.18893879636021071, 0.055], 'bevel': 0.006},
               'material': 'book_red',
               'feature': 'book',
               'grounded': True},
              {'id': 'book_floor_8',
               'type': 'box',
               'location': [2.3319063260908814, -0.02043919978735298, 0.09],
               'rotation': [0, 0, 1.1935963466229818],
               'params': {'size': [0.28347744233158095, 0.24341104266407504, 0.055], 'bevel': 0.006},
               'material': 'book_blue',
               'feature': 'book',
               'grounded': True},
              {'id': 'vine_wall_left',
               'type': 'vine',
               'location': [0, 0, 0],
               'params': {'points': [[-3.55, 1.05, 0.05],
                                     [-3.45, 1.1, 0.9],
                                     [-3.2, 1.15, 1.8],
                                     [-2.9, 1.1, 2.6],
                                     [-2.55, 1.05, 3.2]],
                          'radius': 0.032,
                          'seed': 51,
                          'leaves': 84,
                          'flowers': 20,
                          'thorns': 30,
                          'leaf_material': 'leaf',
                          'flower_material': 'flower_red',
                          'flower_white_material': 'flower_white',
                          'thorn_material': 'thorn'},
               'material': 'vine',
               'feature': 'vine'},
              {'id': 'vine_shelf',
               'type': 'vine',
               'location': [0, 0, 0],
               'params': {'points': [[-0.55, 0.0, 0.1],
                                     [-0.45, 0.15, 0.9],
                                     [-0.3, 0.35, 1.7],
                                     [-0.18, 0.5, 2.4],
                                     [-0.05, 0.55, 3.0]],
                          'radius': 0.028,
                          'seed': 52,
                          'leaves': 84,
                          'flowers': 20,
                          'thorns': 30,
                          'leaf_material': 'leaf',
                          'flower_material': 'flower_red',
                          'flower_white_material': 'flower_white',
                          'thorn_material': 'thorn'},
               'material': 'vine',
               'feature': 'vine'},
              {'id': 'vine_window_left',
               'type': 'vine',
               'location': [0, 0, 0],
               'params': {'points': [[0.95, 0.7, 0.2],
                                     [0.9, 0.72, 1.2],
                                     [1.0, 0.72, 2.3],
                                     [1.25, 0.74, 3.5],
                                     [1.6, 0.76, 4.35]],
                          'radius': 0.034,
                          'seed': 53,
                          'leaves': 84,
                          'flowers': 20,
                          'thorns': 30,
                          'leaf_material': 'leaf',
                          'flower_material': 'flower_red',
                          'flower_white_material': 'flower_white',
                          'thorn_material': 'thorn'},
               'material': 'vine',
               'feature': 'vine'},
              {'id': 'vine_window_right',
               'type': 'vine',
               'location': [0, 0, 0],
               'params': {'points': [[3.55, 0.9, 0.15], [3.62, 0.9, 1.1], [3.55, 0.9, 2.1], [3.35, 0.9, 3.0]],
                          'radius': 0.03,
                          'seed': 54,
                          'leaves': 84,
                          'flowers': 20,
                          'thorns': 30,
                          'leaf_material': 'leaf',
                          'flower_material': 'flower_red',
                          'flower_white_material': 'flower_white',
                          'thorn_material': 'thorn'},
               'material': 'vine',
               'feature': 'vine'},
              {'id': 'vine_foreground',
               'type': 'vine',
               'location': [0, 0, 0],
               'params': {'points': [[3.4, -1.2, 0.05], [3.05, -1.45, 0.45], [2.65, -1.65, 0.85], [2.2, -1.85, 1.15]],
                          'radius': 0.026,
                          'seed': 55,
                          'leaves': 84,
                          'flowers': 20,
                          'thorns': 30,
                          'leaf_material': 'leaf',
                          'flower_material': 'flower_red',
                          'flower_white_material': 'flower_white',
                          'thorn_material': 'thorn'},
               'material': 'vine',
               'feature': 'vine'},
              {'id': 'moss_left',
               'type': 'moss_patch',
               'location': [-3.0, -1.0, 0.02],
               'params': {'radius': 1.25, 'clumps': 38, 'blades': 82, 'seed': 61, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'moss_front',
               'type': 'moss_patch',
               'location': [-0.3, -2.25, 0.02],
               'params': {'radius': 1.15, 'clumps': 38, 'blades': 82, 'seed': 62, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'moss_right',
               'type': 'moss_patch',
               'location': [2.7, -1.75, 0.02],
               'params': {'radius': 1.25, 'clumps': 38, 'blades': 82, 'seed': 63, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'moss_window',
               'type': 'moss_patch',
               'location': [2.3, -0.55, 0.02],
               'params': {'radius': 0.75, 'clumps': 38, 'blades': 82, 'seed': 64, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'caustic',
               'type': 'caustic_patch',
               'location': [1.55, -1.05, 0.035],
               'params': {'size': [3.8, 2.6],
                          'nx': 7,
                          'ny': 6,
                          'seed': 71,
                          'emission': 0.8,
                          'alpha': 0.35,
                          'materials': ['caustic_red', 'caustic_yellow', 'caustic_green', 'caustic_blue'],
                          'scale': 5.5},
               'feature': 'caustic',
               'grounded': True},
              {'id': 'platform_rim',
               'type': 'rock_cluster',
               'location': [0, 0, -0.18],
               'params': {'radius': 4.6, 'inner': 3.8, 'count': 64, 'ring': True, 'ratio': 0.72, 'seed': 91},
               'material': 'stone_base',
               'feature': 'stone_floor',
               'grounded': False},
              {'id': 'arch_rocks_left',
               'type': 'rock_cluster',
               'location': [1.05, 0.9, 1.6],
               'params': {'radius': 0.55, 'count': 9, 'seed': 92, 'height': 2.2},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'arch_rocks_right',
               'type': 'rock_cluster',
               'location': [3.5, 0.9, 1.6],
               'params': {'radius': 0.55, 'count': 9, 'seed': 93, 'height': 2.2},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'arch_rocks_top',
               'type': 'rock_cluster',
               'location': [2.3, 0.9, 4.55],
               'params': {'radius': 0.9, 'count': 12, 'seed': 94, 'height': 0.5},
               'material': 'stone_dark',
               'feature': 'stone_wall'},
              {'id': 'moss_left2',
               'type': 'moss_patch',
               'location': [-3.6, -1.8, 0.02],
               'params': {'radius': 1.1, 'clumps': 38, 'blades': 82, 'seed': 65, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'moss_right2',
               'type': 'moss_patch',
               'location': [3.2, -0.8, 0.02],
               'params': {'radius': 1.0, 'clumps': 38, 'blades': 82, 'seed': 66, 'grass_material': 'grass'},
               'material': 'moss',
               'feature': 'moss',
               'grounded': True},
              {'id': 'open_book_floor',
               'type': 'box',
               'location': [-2.2, -1.15, 0.07],
               'rotation': [0, 0, 0.35],
               'params': {'size': [0.38, 0.3, 0.035], 'bevel': 0.004},
               'material': 'paper',
               'feature': 'book',
               'grounded': True},
              {'id': 'open_book_floor_2',
               'type': 'box',
               'location': [-1.75, -1.45, 0.06],
               'rotation': [0, 0, -0.5],
               'params': {'size': [0.34, 0.26, 0.032], 'bevel': 0.004},
               'material': 'paper',
               'feature': 'book',
               'grounded': True}],
 'lights': [{'name': 'Key',
             'type': 'AREA',
             'location': [-4.5, -5.5, 6.0],
             'target': [0.0, 0.0, 2.0],
             'energy': 360,
             'size': 4.2,
             'color': [1.0, 0.95, 0.86]},
            {'name': 'WindowGlow',
             'type': 'AREA',
             'location': [2.3, 1.7, 2.8],
             'target': [1.7, -1.8, 0.3],
             'energy': 900,
             'size': 2.6,
             'size_y': 3.2,
             'color': [1.0, 0.74, 0.34]},
            {'name': 'Fill',
             'type': 'AREA',
             'location': [5.5, -3.5, 4.5],
             'target': [1.5, 0.0, 2.0],
             'energy': 120,
             'size': 3.0,
             'color': [0.55, 0.75, 1.0]},
            {'name': 'Rim',
             'type': 'AREA',
             'location': [-1.0, 4.0, 5.5],
             'target': [0.0, 0.0, 2.0],
             'energy': 180,
             'size': 3.2,
             'color': [0.75, 1.0, 0.75]},
            {'name': 'WindowCore',
             'type': 'POINT',
             'location': [2.3, 0.9, 2.2],
             'energy': 100,
             'radius': 0.5,
             'color': [1.0, 0.8, 0.45]},
            {'name': 'WindowSpot',
             'type': 'SPOT',
             'location': [2.2, 0.45, 3.6],
             'target': [1.25, -1.35, 0.1],
             'energy': 420,
             'spot_size': 78,
             'spot_blend': 0.45,
             'color': [1.0, 0.78, 0.4]},
            {'name': 'CausticRed',
             'type': 'POINT',
             'location': [0.8, -1.1, 0.45],
             'energy': 32,
             'radius': 0.45,
             'color': [1.0, 0.15, 0.1]},
            {'name': 'CausticBlue',
             'type': 'POINT',
             'location': [1.9, -1.55, 0.4],
             'energy': 30,
             'radius': 0.45,
             'color': [0.2, 0.45, 1.0]},
            {'name': 'CausticGreen',
             'type': 'POINT',
             'location': [2.55, -0.8, 0.35],
             'energy': 22,
             'radius': 0.4,
             'color': [0.3, 1.0, 0.3]},
            {'name': 'CausticYellow',
             'type': 'POINT',
             'location': [1.4, -0.5, 0.55],
             'energy': 38,
             'radius': 0.4,
             'color': [1.0, 0.85, 0.2]}],
 'cameras': [{'name': 'Camera_Hero', 'location': [-6.4, -11.0, 6.8], 'look_at': [0.4, 0.0, 1.8], 'lens': 48},
             {'name': 'Camera_Window', 'location': [0.3, -5.2, 3.4], 'look_at': [2.1, 0.6, 2.7], 'lens': 68}],
 'render': {'engine': 'BLENDER_EEVEE',
            'resolution': [1280, 752],
            'samples': 32,
            'view_transform': 'Standard',
            'look': 'None'},
 'world': {'color': [0.05, 0.05, 0.06, 1], 'strength': 0.55}}

_HERE = os.path.dirname(os.path.abspath(__file__))
SPEC_PATH = os.path.join(_HERE, "scene_spec.json")
OUT_BLEND = os.path.join(_HERE, "output", "final.blend")
EXPORT_GLB = False
os.makedirs(os.path.join(_HERE, "output"), exist_ok=True)
open(SPEC_PATH, "w", encoding="utf-8").write(json.dumps(SPEC, ensure_ascii=False))

# ---------------------------------------------------------------- scene setup
def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def make_material(info):
    mat = bpy.data.materials.new(info["name"])
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    color = info.get("base_color", [0.8, 0.8, 0.8, 1])
    if info.get("volume"):
        out = nodes.get("Material Output")
        vol = nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Density"].default_value = info.get("density", 0.02)
        vol.inputs["Color"].default_value = color
        vol.inputs["Emission Color"].default_value = info.get("emission", color)
        vol.inputs["Emission Strength"].default_value = info.get("emission_strength", 0.2)
        links.new(vol.outputs["Volume"], out.inputs["Volume"])
        return mat
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = info.get("roughness", 0.8)
    bsdf.inputs["Metallic"].default_value = info.get("metallic", 0.0)
    if "emission" in info:
        bsdf.inputs["Emission Color"].default_value = info["emission"]
        bsdf.inputs["Emission Strength"].default_value = info.get("emission_strength", 1.0)
    if info.get("alpha", 1.0) < 1.0:
        bsdf.inputs["Alpha"].default_value = info["alpha"]
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass

    noise = info.get("noise")
    if noise:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise.get("scale", 8.0)
        tex.inputs["Detail"].default_value = noise.get("detail", 4.0)
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = noise.get("strength", 0.2)
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    color_noise = info.get("color_noise")
    if color_noise:
        tex2 = nodes.new("ShaderNodeTexNoise")
        tex2.inputs["Scale"].default_value = color_noise.get("scale", 5.0)
        tex2.inputs["Detail"].default_value = color_noise.get("detail", 6.0)
        ramp = nodes.new("ShaderNodeValToRGB")
        els = ramp.color_ramp.elements
        els[0].color = color_noise.get("dark", color)
        els[1].color = color_noise.get("light", color)
        links.new(tex2.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def tag(obj, feature=None, grounded=False, subject=False):
    if feature:
        obj["bp_feature"] = feature
    obj["bp_grounded"] = bool(grounded)
    if subject:
        obj["bp_subject"] = True
    return obj


def assign(obj, mat):
    if mat:
        obj.data.materials.append(mat)


def parent(obj, root):
    if root:
        obj.parent = root
        obj.matrix_parent_inverse = root.matrix_world.inverted()


def empty(name, loc=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return obj


def look_rotation(loc, target):
    direction = Vector(target) - Vector(loc)
    return direction.to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- primitives
def add_bevel(obj, width=0.02, segments=2):
    if not width:
        return
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


def add_box(name, size, loc, rot=(0, 0, 0), mat=None, feature=None, grounded=False, subject=False, parent_obj=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    assign(obj, mat)
    add_bevel(obj, bevel)
    tag(obj, feature, grounded, subject)
    parent(obj, parent_obj)
    return obj


def add_cylinder(name, radius, depth, loc, rot=(0, 0, 0), mat=None, verts=16, feature=None, grounded=False, parent_obj=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    tag(obj, feature, False, False)
    if feature:
        obj["bp_feature"] = feature
    obj["bp_grounded"] = grounded
    parent(obj, parent_obj)
    return obj


def add_sphere(name, radius, loc, scale=(1, 1, 1), mat=None, ico=True, feature=None, grounded=False, parent_obj=None):
    if ico:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=loc)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    assign(obj, mat)
    tag(obj, feature, grounded)
    parent(obj, parent_obj)
    return obj


def add_cone(name, radius, depth, loc, rot=(0, 0, 0), mat=None, feature=None, parent_obj=None):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    tag(obj, feature)
    parent(obj, parent_obj)
    return obj


def add_torus(name, major, minor, loc, rot=(0, 0, 0), mat=None, parent_obj=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                    major_segments=24, minor_segments=8,
                                    location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    parent(obj, parent_obj)
    return obj


# ---------------------------------------------------------------- special builders
def arch_half_width(u, width):
    """u: 0 at spring line, 1 at apex."""
    return max(0.0, (width / 2) * (1 - u ** 1.7) ** 0.62)


def build_arch_frame(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    w, h = p.get("width", 2.4), p.get("height", 4.4)
    t, d = p.get("thickness", 0.28), p.get("depth", 0.36)
    spring = p.get("spring", 0.55) * h
    mat = mats[ent["material"]]
    feat = ent.get("feature", "gothic_window")
    rng = random.Random(p.get("seed", 1))
    root = empty(f"ArchFrame_{ent['id']}", (loc[0], loc[1], loc[2]))

    # 基座与两侧立柱
    add_box(f"{ent['id']}_sill", (w + 2 * t, d, t * 0.8), (loc[0], loc[1], loc[2] + t * 0.4),
            mat=mat, feature=feat, grounded=True, parent_obj=root)
    for sx in (-1, 1):
        add_box(f"{ent['id']}_pillar_{sx}", (t, d, spring),
                (loc[0] + sx * (w / 2), loc[1], loc[2] + spring / 2),
                mat=mat, feature=feat, parent_obj=root)

    # 尖拱段：沿轮廓摆梯形石块
    steps = 14
    for sx in (-1, 1):
        prev = None
        for i in range(steps + 1):
            u = i / steps
            x = sx * arch_half_width(u, w)
            z = loc[2] + spring + u * (h - spring)
            if prev is not None:
                px, pz = prev
                cx, cz = (x + px) / 2, (z + pz) / 2
                length = math.hypot(x - px, z - pz)
                angle = math.atan2(x - px, z - pz)
                add_box(f"{ent['id']}_arch_{sx}_{i}", (t, d, length + t * 0.4),
                        (loc[0] + cx, loc[1], cz), rot=(0, angle, 0),
                        mat=mat, feature=feat, parent_obj=root)
                if i % 2 == 0:
                    add_box(f"{ent['id']}_voussoir_{sx}_{i}", (t * 1.15, d * 1.08, length * 0.92),
                            (loc[0] + cx, loc[1] + rng.uniform(-0.02, 0.02), cz),
                            rot=(rng.uniform(-0.04, 0.04), angle + rng.uniform(-0.05, 0.05), 0),
                            mat=mat, feature=feat, parent_obj=root)
            prev = (x, z)

    # 顶部拱心石
    add_box(f"{ent['id']}_keystone", (t * 1.4, d * 1.1, t * 1.6),
            (loc[0], loc[1], loc[2] + h), mat=mat, feature=feat, parent_obj=root)
    return root


def build_arch_glass(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    w, h = p.get("width", 2.0), p.get("height", 4.1)
    rows = p.get("rows", 32)
    max_cols = p.get("max_cols", 8)
    glass_names = p.get("glass_materials") or [m for m in mats if m.startswith("glass_")]
    rng = random.Random(p.get("seed", 7))
    gap = p.get("gap", 0.016)
    y = loc[1] - p.get("offset", 0.10)

    row_weights = [rng.uniform(0.6, 1.4) for _ in range(rows)]
    row_total = sum(row_weights)
    verts, faces, face_mats = [], [], []
    t_cursor = 0.0
    for weight in row_weights:
        t0 = t_cursor / row_total
        t_cursor += weight
        t1 = t_cursor / row_total
        z0, z1 = loc[2] + t0 * h, loc[2] + t1 * h
        if t1 <= 0.55:
            half = w / 2
        else:
            half = arch_half_width((t1 - 0.55) / 0.45, w)
        if half < 0.04 or z1 - z0 < 0.015:
            continue
        n = 1 if half < 0.14 else rng.randint(3, max_cols)
        col_weights = [rng.uniform(0.55, 1.45) for _ in range(n)]
        col_total = sum(col_weights)
        x_cursor = loc[0] - half
        for cw in col_weights:
            span = 2 * half * cw / col_total
            x0 = x_cursor + gap
            x1 = x_cursor + span - gap
            x_cursor += span
            if x1 - x0 < 0.02 or z1 - z0 < 0.02:
                continue
            zz0, zz1 = z0 + gap, z1 - gap
            # 两个三角碎片，中间留铅条缝
            if rng.random() < 0.5:
                tris = [(x0, zz0), (x1, zz0), (x1, zz1)]
                tris2 = [(x0, zz0), (x1, zz1), (x0, zz1)]
            else:
                tris = [(x0, zz0), (x1, zz0), (x0, zz1)]
                tris2 = [(x1, zz0), (x1, zz1), (x0, zz1)]
            for tri in (tris, tris2):
                cx = sum(v[0] for v in tri) / 3
                cz = sum(v[1] for v in tri) / 3
                inset = 0.06
                base = len(verts)
                for vx, vz in tri:
                    verts.append((vx + (cx - vx) * inset, y, vz + (cz - vz) * inset))
                faces.append((base, base + 1, base + 2))
                face_mats.append(rng.randrange(len(glass_names)))
    mesh = bpy.data.meshes.new(f"{ent['id']}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(f"{ent['id']}_glass", mesh)
    bpy.context.collection.objects.link(obj)
    for name in glass_names:
        mesh.materials.append(mats[name])
    for poly, mi in zip(mesh.polygons, face_mats):
        poly.material_index = mi
    tag(obj, ent.get("feature", "gothic_window"), False, True)
    return obj


def build_bookshelf(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    w, h, d = p.get("width", 2.0), p.get("height", 2.6), p.get("depth", 0.7)
    wood = mats[ent["material"]]
    book_mats = [mats[n] for n in p.get("book_materials", []) if n in mats]
    rng = random.Random(p.get("seed", 11))
    root = empty(f"Bookshelf_{ent['id']}", (loc[0], loc[1], loc[2]))
    feat = ent.get("feature", "bookshelf")

    add_box(f"{ent['id']}_back", (w, 0.08, h), (loc[0], loc[1] + d / 2, loc[2] + h / 2),
            mat=wood, feature=feat, grounded=True, subject=True, parent_obj=root, bevel=0.02)
    for sx in (-1, 1):
        add_box(f"{ent['id']}_side_{sx}", (0.1, d, h), (loc[0] + sx * (w / 2 - 0.05), loc[1], loc[2] + h / 2),
                mat=wood, feature=feat, parent_obj=root, bevel=0.015)
    for i, zf in enumerate((0.03, 0.34, 0.64, 0.92)):
        add_box(f"{ent['id']}_shelf_{i}", (w - 0.1, d, 0.08), (loc[0], loc[1], loc[2] + h * zf),
                mat=wood, feature=feat, parent_obj=root, bevel=0.012)
    # 檐口 / 踢脚 / 侧柱
    add_box(f"{ent['id']}_cornice", (w + 0.16, d + 0.08, 0.12),
            (loc[0], loc[1], loc[2] + h + 0.02), mat=wood, feature=feat,
            parent_obj=root, bevel=0.012)
    add_box(f"{ent['id']}_plinth", (w + 0.12, d + 0.06, 0.12),
            (loc[0], loc[1], loc[2] + 0.06), mat=wood, feature=feat,
            parent_obj=root, bevel=0.012)
    for sx in (-1, 1):
        add_box(f"{ent['id']}_pilaster_{sx}", (0.08, d + 0.04, h * 0.92),
                (loc[0] + sx * (w / 2 + 0.01), loc[1], loc[2] + h * 0.46),
                mat=wood, feature=feat, parent_obj=root, bevel=0.008)

    # 顶部装饰山花 + 十字
    add_box(f"{ent['id']}_pediment", (w * 0.9, 0.18, 0.28), (loc[0], loc[1] - d / 2 + 0.04, loc[2] + h + 0.1),
            mat=wood, feature=feat, parent_obj=root)
    add_box(f"{ent['id']}_cross_v", (0.06, 0.1, 0.22), (loc[0], loc[1] - d / 2 - 0.02, loc[2] + h + 0.34),
            mat=wood, feature=feat, parent_obj=root)
    add_box(f"{ent['id']}_cross_h", (0.2, 0.1, 0.06), (loc[0], loc[1] - d / 2 - 0.02, loc[2] + h + 0.34),
            mat=wood, feature=feat, parent_obj=root)

    paper = mats.get("paper")
    if book_mats:
        for si, zf in enumerate((0.08, 0.38, 0.68)):
            x = loc[0] - w / 2 + 0.18
            while x < loc[0] + w / 2 - 0.18:
                bw = rng.uniform(0.06, 0.14)
                bh = rng.uniform(0.2, 0.34)
                bd = rng.uniform(0.24, 0.42)
                mat = rng.choice(book_mats)
                tilt = rng.uniform(-0.18, 0.18)
                add_box(f"{ent['id']}_book_{si}_{round(x,2)}", (bw, bd, bh),
                        (x, loc[1] - d / 2 + bd / 2 + 0.06, loc[2] + h * zf + bh / 2),
                        rot=(0, 0, tilt), mat=mat, feature="book", parent_obj=root,
                        bevel=0.006)
                if paper:
                    add_box(f"{ent['id']}_pages_{si}_{round(x,2)}",
                            (bw * 0.82, 0.05, bh * 0.8),
                            (x, loc[1] - d / 2 + 0.12, loc[2] + h * zf + bh / 2),
                            rot=(0, 0, tilt), mat=paper, feature="book",
                            parent_obj=root, bevel=0.002)
                x += bw + rng.uniform(0.02, 0.06)
    if paper:
        add_box(f"{ent['id']}_open_book", (w * 0.42, 0.34, 0.04),
                (loc[0] - w * 0.18, loc[1] - d / 2 + 0.22, loc[2] + h * 0.34 + 0.05),
                rot=(0, 0, 0.12), mat=paper, feature="book", parent_obj=root,
                bevel=0.004)
    return root


def build_globe(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    r = p.get("radius", 0.34)
    mat = mats[ent["material"]]
    metal = mats.get(p.get("metal_material", ""))
    root = empty(f"Globe_{ent['id']}", loc)
    add_sphere(f"{ent['id']}_ball", r, (loc[0], loc[1], loc[2] + r * 1.2), mat=mat,
               feature=ent.get("feature", "globe"), parent_obj=root)
    add_torus(f"{ent['id']}_ring", r * 1.15, 0.03, (loc[0], loc[1], loc[2] + r * 1.2),
              rot=(math.radians(70), 0, 0), mat=metal or mat, parent_obj=root)
    add_cylinder(f"{ent['id']}_stand", r * 0.12, r * 0.9, (loc[0], loc[1], loc[2] + r * 0.45),
                 mat=metal or mat, parent_obj=root)
    return root


def add_leaf_card(name, size, loc, rot, mat, feature="vine"):
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    verts = [(-0.5, 0, 0), (0, 0.55, 0), (0.5, 0, 0), (0, -0.55, 0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.scale = (size, size, size)
    obj.rotation_euler = rot
    assign(obj, mat)
    tag(obj, feature, False)
    return obj


def build_vine(ent, mats):
    p = ent.get("params", {})
    points = [tuple(pt) for pt in p.get("points", [])]
    if len(points) < 2:
        return None
    radius = p.get("radius", 0.035)
    mat = mats[ent["material"]]
    leaf = mats.get(p.get("leaf_material", ""))
    flower_red = mats.get(p.get("flower_material", ""))
    flower_white = mats.get(p.get("flower_white_material", ""))
    thorn = mats.get(p.get("thorn_material", ""))
    rng = random.Random(p.get("seed", 3))
    feat = ent.get("feature", "vine")

    curve = bpy.data.curves.new(f"{ent['id']}_curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1)
    obj = bpy.data.objects.new(f"{ent['id']}_stem", curve)
    bpy.context.collection.objects.link(obj)
    assign(obj, mat)
    tag(obj, feat, False)

    # 沿曲线放叶片、花与尖刺
    for k in range(p.get("leaves", 18)):
        i = rng.randrange(len(points) - 1)
        a, b = Vector(points[i]), Vector(points[i + 1])
        t = rng.random()
        pos = a.lerp(b, t) + Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.14)))
        for j in range(2):
            p2 = pos + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(-0.06, 0.06)))
            add_leaf_card(f"{ent['id']}_leaf_{k}_{j}", rng.uniform(0.18, 0.32), p2,
                          (rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0, 3.14)),
                          leaf, feat)
    for k in range(p.get("flowers", 5)):
        i = rng.randrange(len(points) - 1)
        pos = Vector(points[i]).lerp(Vector(points[i + 1]), rng.random())
        m = flower_red if rng.random() < 0.65 else flower_white
        size = rng.uniform(0.05, 0.08)
        for petal in range(5):
            ang = 2 * math.pi * petal / 5 + rng.uniform(-0.3, 0.3)
            off = Vector((math.cos(ang) * size * 0.55, math.sin(ang) * size * 0.55, 0))
            add_leaf_card(f"{ent['id']}_flower_{k}_{petal}", size,
                          (pos.x + off.x, pos.y + off.y, pos.z + off.z),
                          (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), ang),
                          m, "flower")
        add_sphere(f"{ent['id']}_flower_core_{k}", size * 0.35, pos,
                   mat=flower_white, feature="flower", parent_obj=None)
    if thorn:
        for _ in range(p.get("thorns", 8)):
            i = rng.randrange(len(points) - 1)
            pos = Vector(points[i]).lerp(Vector(points[i + 1]), rng.random())
            add_cone(f"{ent['id']}_thorn_{_}", 0.015, 0.08, pos,
                     rot=(rng.uniform(0, 1.5), rng.uniform(0, 1.5), 0), mat=thorn, feature="thorn")
    return obj


def build_moss_patch(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    radius = p.get("radius", 1.0)
    mat = mats[ent["material"]]
    grass = mats.get(p.get("grass_material", ""))
    rng = random.Random(p.get("seed", 5))
    root = empty(f"Moss_{ent['id']}", loc)
    for i in range(p.get("clumps", 10)):
        x = loc[0] + rng.uniform(-radius, radius)
        y = loc[1] + rng.uniform(-radius, radius)
        r = rng.uniform(0.07, 0.17)
        add_sphere(f"{ent['id']}_moss_{i}", r, (x, y, loc[2] + r * 0.18),
                   scale=(1.35, 1.35, 0.28), mat=mat, feature=ent.get("feature", "moss"),
                   grounded=True, parent_obj=root)
    if grass:
        for i in range(p.get("blades", 20)):
            x = loc[0] + rng.uniform(-radius, radius)
            y = loc[1] + rng.uniform(-radius, radius)
            h = rng.uniform(0.08, 0.22)
            add_cone(f"{ent['id']}_grass_{i}", 0.02, h, (x, y, loc[2] + h / 2),
                     rot=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0), mat=grass,
                     feature=ent.get("feature", "moss"), parent_obj=root)
    return root


def build_rock_cluster(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    radius = p.get("radius", 1.2)
    height = p.get("height", 0.0)
    rng = random.Random(p.get("seed", 9))
    mat = mats[ent["material"]]
    root = empty(f"Rocks_{ent['id']}", loc)
    count = p.get("count", 12)
    ring = bool(p.get("ring"))
    inner = p.get("inner", radius * 0.8)
    for i in range(count):
        if ring:
            ang = 2 * math.pi * i / count + rng.uniform(-0.08, 0.08)
            rad = rng.uniform(inner, radius)
            x = loc[0] + math.cos(ang) * rad
            y = loc[1] + math.sin(ang) * rad * p.get("ratio", 0.72)
        else:
            x = loc[0] + rng.uniform(-radius, radius)
            y = loc[1] + rng.uniform(-radius * 0.6, radius * 0.6)
        sx = rng.uniform(0.2, 0.65)
        sy = rng.uniform(0.2, 0.5)
        sz = rng.uniform(0.2, 0.7)
        z = loc[2] + (rng.uniform(0, height) if height else 0.0) + sz / 2 + rng.uniform(-0.05, 0.1)
        rock = add_box(f"{ent['id']}_rock_{i}", (sx, sy, sz),
                (x, y, z),
                rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3.14)),
                mat=mat, feature=ent.get("feature", "stone"),
                grounded=ent.get("grounded", False), parent_obj=root)
        add_bevel(rock, rng.uniform(0.01, 0.035))
    return root


def build_wall_patch(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    width, height = p.get("width", 3.0), p.get("height", 3.0)
    depth = p.get("depth", 0.45)
    layers = p.get("layers", max(1, int(height / 0.45)))
    block = p.get("block", 0.5)
    rng = random.Random(p.get("seed", 41))
    mat = mats[ent["material"]]
    root = empty(f"Wall_{ent['id']}", loc)
    bh = height / layers
    for j in range(layers):
        z = loc[2] + bh * (j + 0.5) + rng.uniform(-0.04, 0.04)
        x = loc[0] - width / 2
        offset = (j % 2) * block * 0.5
        x += offset
        while x < loc[0] + width / 2:
            bw = rng.uniform(block * 0.7, block * 1.2)
            if rng.random() < p.get("ruined", 0.12):
                x += bw + 0.03
                continue
            if x + bw > loc[0] + width / 2:
                bw = loc[0] + width / 2 - x
                if bw < 0.15:
                    break
            add_box(f"{ent['id']}_block_{j}_{round(x,2)}", (bw, depth, bh * rng.uniform(0.85, 1.0)),
                    (x + bw / 2, loc[1] + rng.uniform(-0.05, 0.05), z),
                    rot=(0, rng.uniform(-0.02, 0.02), rng.uniform(-0.03, 0.03)),
                    mat=mat, feature=ent.get("feature", "stone_wall"),
                    grounded=False, parent_obj=root, bevel=0.015)
            x += bw + 0.03
    return root


def build_slab_patch(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    area = p.get("area", [6.0, 3.0])
    count = p.get("count", 30)
    rng = random.Random(p.get("seed", 21))
    mat = mats[ent["material"]]
    root = empty(f"Slabs_{ent['id']}", loc)
    for i in range(count):
        x = loc[0] + rng.uniform(-area[0] / 2, area[0] / 2)
        y = loc[1] + rng.uniform(-area[1] / 2, area[1] / 2)
        w = rng.uniform(0.35, 0.8)
        d = rng.uniform(0.3, 0.65)
        z = loc[2] + rng.uniform(0.0, 0.03)
        add_box(f"{ent['id']}_slab_{i}", (w, d, 0.08), (x, y, z),
                rot=(0, 0, rng.uniform(-0.12, 0.12)), mat=mat,
                feature=ent.get("feature", "floor"), grounded=True, parent_obj=root,
                bevel=0.012)
    return root


def build_caustic_patch(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    size = p.get("size", [2.5, 2.0])
    rng = random.Random(p.get("seed", 13))
    n = p.get("segments", 18)
    verts = [(loc[0], loc[1], loc[2])]
    for i in range(n):
        ang = 2 * math.pi * i / n
        rad = rng.uniform(0.82, 1.0)
        verts.append((loc[0] + math.cos(ang) * size[0] / 2 * rad,
                      loc[1] + math.sin(ang) * size[1] / 2 * rad,
                      loc[2] + rng.uniform(0.0, 0.02)))
    faces = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
    mesh = bpy.data.meshes.new(f"{ent['id']}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(f"{ent['id']}_caustic", mesh)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new(f"caustic_projection_{ent['id']}")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexCoord")
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = p.get("scale", 3.2)
    links.new(tex.outputs["Generated"], vor.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    colors = p.get("colors", [[1.0, 0.15, 0.1, 1], [1.0, 0.8, 0.15, 1],
                              [0.2, 0.9, 0.3, 1], [0.2, 0.4, 1.0, 1]])
    els = ramp.color_ramp.elements
    for i, col in enumerate(colors):
        if i == 0:
            els[0].position, els[0].color = 0.0, col
        elif i == 1:
            els[1].position, els[1].color = 0.28, col
        else:
            els.new(i / len(colors)).color = col
    links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    try:
        bsdf.inputs["Emission Color"].default_value = [0.9, 0.8, 0.6, 1]
        bsdf.inputs["Emission Strength"].default_value = p.get("emission", 2.2)
    except Exception:
        pass
    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    links.new(tex.outputs["Generated"], grad.inputs["Vector"])
    mathn = nodes.new("ShaderNodeMath")
    mathn.operation = "MULTIPLY"
    mathn.inputs[1].default_value = p.get("alpha", 0.45)
    links.new(grad.outputs["Fac"], mathn.inputs[0])
    links.new(mathn.outputs["Value"], bsdf.inputs["Alpha"])
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass
    mesh.materials.append(mat)
    tag(obj, ent.get("feature", "caustic"), True, False)
    return obj


def build_caustic_blob(ent, mats):
    p = ent.get("params", {})
    loc = ent["location"]
    size = p.get("size", [1.5, 1.2])
    n = p.get("segments", 18)
    rng = random.Random(p.get("seed", 19))
    verts = [(loc[0], loc[1], loc[2])]
    for i in range(n):
        ang = 2 * math.pi * i / n
        rad = rng.uniform(0.82, 1.0)
        verts.append((loc[0] + math.cos(ang) * size[0] / 2 * rad,
                      loc[1] + math.sin(ang) * size[1] / 2 * rad,
                      loc[2] + rng.uniform(0.0, 0.02)))
    faces = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
    mesh = bpy.data.meshes.new(f"{ent['id']}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(f"{ent['id']}_blob", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(mats[ent["material"]])
    tag(obj, ent.get("feature", "caustic"), True, False)
    return obj


def build_light_shaft(ent, mats):
    p = ent.get("params", {})
    start = Vector(p.get("start", [2.25, 0.6, 3.6]))
    end = Vector(p.get("end", [1.4, -1.2, 0.1]))
    length = max(0.01, (end - start).length)
    mid = (start + end) / 2
    bpy.ops.mesh.primitive_cone_add(vertices=24,
                                    radius1=p.get("radius_start", 0.15),
                                    radius2=p.get("radius_end", 1.2),
                                    depth=length, location=mid)
    obj = bpy.context.object
    obj.name = f"{ent['id']}_shaft"
    direction = (end - start).normalized()
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction)
    assign(obj, mats.get(ent.get("material")))
    tag(obj, ent.get("feature"), False)
    return obj


def build_text(ent, mats):
    p = ent.get("params", {})
    curve = bpy.data.curves.new(f"{ent['id']}_font", type="FONT")
    curve.body = p.get("body", "TEXT")
    curve.size = p.get("size", 0.4)
    curve.extrude = 0.01
    curve.align_x = "CENTER"
    obj = bpy.data.objects.new(ent["id"], curve)
    bpy.context.collection.objects.link(obj)
    obj.location = ent["location"]
    obj.rotation_euler = p.get("rotation", (0, 0, 0))
    assign(obj, mats.get(ent.get("material")))
    tag(obj, ent.get("feature"), ent.get("grounded", False))
    return obj


BUILDERS = {
    "arch_frame": build_arch_frame,
    "arch_glass": build_arch_glass,
    "bookshelf": build_bookshelf,
    "globe": build_globe,
    "globe": build_globe,
    "vine": build_vine,
    "moss_patch": build_moss_patch,
    "rock_cluster": build_rock_cluster,
    "slab_patch": build_slab_patch,
    "wall_patch": build_wall_patch,
    "caustic_patch": build_caustic_patch,
    "light_shaft": build_light_shaft,
    "caustic_blob": build_caustic_blob,
    "text": build_text,
}


def build_entity(ent, mats):
    etype = ent["type"]
    if etype in BUILDERS:
        return BUILDERS[etype](ent, mats)
    p = ent.get("params", {})
    loc = ent["location"]
    rot = ent.get("rotation", (0, 0, 0))
    if etype == "box":
        return add_box(ent["id"], tuple(p.get("size", [1, 1, 1])), loc, rot,
                       mats.get(ent.get("material")), ent.get("feature"),
                       ent.get("grounded", False), ent.get("subject", False),
                       bevel=p.get("bevel", 0.0))
    if etype == "cylinder":
        return add_cylinder(ent["id"], p.get("radius", 0.5), p.get("depth", 1),
                            loc, rot, mats.get(ent.get("material")),
                            p.get("verts", 16), ent.get("feature"), ent.get("grounded", False))
    if etype in ("uv_sphere", "ico_sphere"):
        return add_sphere(ent["id"], p.get("radius", 0.5), loc, tuple(p.get("scale", [1, 1, 1])),
                          mats.get(ent.get("material")), ico=etype == "ico_sphere",
                          feature=ent.get("feature"), grounded=ent.get("grounded", False))
    if etype == "cone":
        return add_cone(ent["id"], p.get("radius", 0.5), p.get("depth", 1), loc, rot,
                        mats.get(ent.get("material")), ent.get("feature"))
    if etype == "torus":
        return add_torus(ent["id"], p.get("major", 0.6), p.get("minor", 0.1), loc, rot,
                         mats.get(ent.get("material")))
    raise ValueError(f"未实现实体类型：{etype}")


# ---------------------------------------------------------------- lights/cameras/render
def add_light(info):
    loc = info["location"]
    target = info.get("target", [0, 0, 0])
    rot = info.get("rotation") or look_rotation(loc, target)
    bpy.ops.object.light_add(type=info["type"], location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = info.get("name", "Light")
    data = obj.data
    data.energy = info.get("energy", 100)
    data.color = info.get("color", [1, 1, 1])
    if info["type"] == "AREA":
        data.shape = "RECTANGLE"
        data.size = info.get("size", 2.0)
        data.size_y = info.get("size_y", info.get("size", 2.0))
    elif info["type"] == "SPOT":
        data.spot_size = math.radians(info.get("spot_size", 60))
        data.spot_blend = info.get("spot_blend", 0.4)
    elif info["type"] == "POINT":
        data.shadow_soft_size = info.get("radius", 0.3)
    return obj


def add_camera(info):
    cam_data = bpy.data.cameras.new(info["name"])
    cam = bpy.data.objects.new(info["name"], cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = info["location"]
    cam.rotation_euler = look_rotation(info["location"], info.get("look_at", [0, 0, 0]))
    cam_data.lens = info.get("lens", 50)
    return cam


def setup_render(spec):
    sc = bpy.context.scene
    engine = spec["render"].get("engine", "BLENDER_EEVEE")
    if engine == "BLENDER_EEVEE":
        for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                sc.render.engine = cand
                break
            except TypeError:
                continue
    else:
        sc.render.engine = engine
    sc.render.resolution_x = spec["render"]["resolution"][0]
    sc.render.resolution_y = spec["render"]["resolution"][1]
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    samples = spec["render"].get("samples", 32)
    if hasattr(sc, "eevee"):
        try:
            sc.eevee.taa_render_samples = samples
        except Exception:
            pass
        try:
            sc.eevee.use_volumetric_lights = True
        except Exception:
            pass
    if hasattr(sc, "cycles"):
        sc.cycles.samples = samples
    try:
        sc.view_settings.view_transform = spec["render"].get("view_transform", "AgX")
        sc.view_settings.look = spec["render"].get("look", "None")
    except Exception:
        pass
    setup_compositor(sc)


def setup_compositor(sc):
    try:
        sc.use_nodes = True
        nt = sc.node_tree
        for node in list(nt.nodes):
            nt.nodes.remove(node)
        rl = nt.nodes.new("CompositorNodeRLayers")
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        glare.quality = "HIGH"
        glare.threshold = 0.9
        glare.size = 7
        try:
            glare.mix = 0.0
        except Exception:
            pass
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
        nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def setup_world(spec):
    world = bpy.data.worlds.new("BPWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = spec.get("world", {}).get("color", [0.02, 0.02, 0.025, 1])
    bg.inputs["Strength"].default_value = spec.get("world", {}).get("strength", 0.3)
    bpy.context.scene.world = world


def main():
    spec = json.loads(open(SPEC_PATH, encoding="utf-8").read())
    reset_scene()
    mats = {m["name"]: make_material(m) for m in spec["materials"]}
    setup_world(spec)

    for ent in spec["entities"]:
        build_entity(ent, mats)
    for light in spec.get("lights", []):
        add_light(light)
    cams = [add_camera(c) for c in spec["cameras"]]
    bpy.context.scene.camera = cams[0]
    setup_render(spec)

    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    if EXPORT_GLB:
        glb = os.path.join(os.path.dirname(OUT_BLEND), "final.glb")
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB")
        print("GLB_OK", glb)

    counts = {t: len([o for o in bpy.data.objects if o.type == t])
              for t in ("MESH", "CURVE", "CAMERA", "LIGHT", "EMPTY", "FONT")}
    stats = {
        "objects": len(bpy.data.objects),
        "counts": counts,
        "materials": len(bpy.data.materials),
        "cameras": [c.name for c in cams],
        "engine": bpy.context.scene.render.engine,
        "resolution": [bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y],
    }
    print("BUILD_OK", OUT_BLEND)
    print("BUILD_STATS", json.dumps(stats, ensure_ascii=False))


main()
