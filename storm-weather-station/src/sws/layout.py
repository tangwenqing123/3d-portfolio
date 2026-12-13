# -*- coding: utf-8 -*-
"""Single source of truth for the station layout (meters, ring centre at the origin, +Y = back).

Values come from the reference-image camera fit (src/tools/cam_fit.py) with the back door
frame (2.0 m) as the scale anchor; see reference-brief.md.
"""

# --- station shell ---------------------------------------------------------------------------
R_OUT = 5.66            # outer radius of the ring wall
R_IN = 4.74             # inner radius of the tall wall
WALL_BODY_H = 2.25      # tall wall body top (coping rises above it)
WALL_TOP_H = 2.43       # top of the coping (reference: rim top at image v~45 on the centre line)
COPING_RISE = 0.22
TALL_AZ = (-90.0, 90.0)
# the coping drops toward both ends of the tall wall, fitted to the reference rim line
# (image v 45 centre / 73 at x=164 / 125 at x=56 / 155 at x=740): (left, right)
RIM_DIP = (0.26, 0.21)
RIM_DIP_START = (30.0, 38.0)   # azimuth where the drop begins
RIM_DIP_SPAN = (58.0, 50.0)
RIM_DIP_POW = (1.6, 1.3)
# ...and steeper over the last degrees next to the wall ends (reference v 166 at x=20 / 155 at
# x=740): (drop, azimuth where it begins, span)
RIM_END = ((0.13, 66.0, 15.0), (0.13, 60.0, 20.0))
PARA_R_IN = 5.05        # inner radius of the low front parapet
PARA_BODY_H = 0.21
PARA_TOP_H = 0.33
BASE_Z = -3.2           # bottom of the tower shell (buried in rock)
WAINSCOT_H = 0.41
WAINSCOT_PROUD = 0.025

# --- back-wall features (azimuth degrees) ---------------------------------------------------
DOOR_AZ = 6.9
DOOR_R_OUT = 0.55       # outer half width of the frame == arch radius
DOOR_BAND = 0.12
DOOR_SPRING = 1.45      # springing line of the arch (frame top = 2.0)
PORTHOLE_AZ = (-41.5, -19.5, 31.3)
PORTHOLE_Z = 1.25
PORTHOLE_R_OPEN = 0.66
PORTHOLE_R_RIM_IN = 0.655
PORTHOLE_R_RIM_OUT = 0.82
PORTHOLE_RIVETS = 10
PORTHOLE_EMBRASURE_R = 1.20   # splayed reveal opens to this radius at the outer face
LANTERN_AZ = (-4.1, 18.3)
LANTERN_Z = (1.80, 1.90)
THERMO_AZ = 18.3
CLOCK_XY = (-0.66, 4.20)

# --- courtyard --------------------------------------------------------------------------------
TRACK_R = 3.35
TRACK_CY = 0.62
TRACK_W = 0.17

# console: front-bottom corners back-projected from image_1 (u,v = 100,366 and 210,346) give a
# 1.70 m front turned 23.5 deg towards image-right, standing 0.5 m back from its front plane
CONSOLE_XY = (-3.455, -1.487)
CONSOLE_YAW = 23.5      # rotation about Z (CCW); the panel faces local -Y
CONSOLE_W = 1.70
CONSOLE_H = 2.00        # body top above the floor (reference: top-left corner z 1.99)
CONSOLE_D = 0.50
CONSOLE_TAPER = 0.06    # fractional narrowing at the top

ACCUM_XY = (-4.10, 1.26)
ACCUM_PED_R = 0.69
ACCUM_CYL_TOP = 0.88
ACCUM_DOME_TOP = 1.34
ACCUM_RING_Z = (1.73, 2.01, 2.30, 2.56)   # four copper tori (re-measured: image v 172/155/138/122)
ACCUM_RING_R = 0.32      # coil centreline radius (outer radius 0.40 m on the reference)
ACCUM_COLLAR_Z = 2.72    # swell of the column just above the top coil
ACCUM_SPHERE_Z = 3.42             # sphere centre (reference: image v~67)
ACCUM_SPHERE_R = 0.215

CABIN_XY = (3.48, 0.91)
CABIN_R = 1.10
CABIN_DOOR_AZ = 206.0   # world azimuth the cabin door faces
CABIN_PLAQUE_AZ = 154.0 # grounding shield on the flank seen by the hero camera
CABIN_SPRING = 2.23     # springing line of the door arches
CABIN_BASE_H = 0.27     # top of the podium = cabin floor
CABIN_PODIUM_R = (1.56, 1.34)   # low teal step, high terracotta step
CABIN_DOME_SPRING = 1.85
CABIN_APEX_Z = 2.95
CABIN_DOOR_R_OUT = 0.60  # outer half width of the door frame (arch radius)
CABIN_DOOR_BAND = 0.13
CABIN_DOOR_TOP = 2.83    # outer top of the door frame

WINDSOCK_XY = (1.47, 1.48)
ANEMO_XY = (-1.58, -3.92)
INSULATOR_XY = (4.20, -2.10)

# --- hero camera (reference fit) -------------------------------------------------------------
CAM_POS = (0.0, -35.11, 16.04)
CAM_TARGET = (0.0, 2.0, 0.0)      # the image-centre ray meets the floor here
CAM_LENS = 118.19                 # mm, 36 mm sensor, 3:2
REF_RES = (768, 512)
