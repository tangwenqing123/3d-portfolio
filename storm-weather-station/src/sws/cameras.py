# -*- coding: utf-8 -*-
"""Cameras."""
import math

import bpy
from mathutils import Vector

from . import layout as L
from .common import coll


def _camera(name, loc, target, lens, col, sensor=36.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.5
    cd.clip_end = 2000.0
    ob = bpy.data.objects.new(name, cd)
    col.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def build_cameras():
    col = coll("COL_Cameras", "COL_StormStation")
    hero = _camera("CAM_Hero", L.CAM_POS, L.CAM_TARGET, L.CAM_LENS, col)
    bpy.context.scene.camera = hero
    # review cameras: front-left low three-quarter, console close-up, cabin close-up
    _camera("CAM_Review_ThreeQuarter", (-9.5, -11.0, 6.2), (0.0, 0.6, 0.9), 40.0, col)
    _camera("CAM_Review_Console", (-5.6, -4.4, 2.3), (L.CONSOLE_XY[0] + 0.3, L.CONSOLE_XY[1] + 0.5, 1.25), 45.0, col)
    _camera("CAM_Review_Cabin", (-0.2, -5.2, 2.9), (L.CABIN_XY[0], L.CABIN_XY[1], 1.4), 50.0, col)
    _camera("CAM_Review_Accumulator", (-1.6, -3.4, 3.6), (L.ACCUM_XY[0], L.ACCUM_XY[1], 2.6), 50.0, col)
    _camera("CAM_Review_Back", (0.0, 35.11, 16.04), (0.0, -2.0, 0.0), L.CAM_LENS, col)
    return hero
