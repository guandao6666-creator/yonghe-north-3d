"""Master sub-meter coordinate blueprint, fonts, elevations, and signage config
for 固始县永和高级中学（北永和 / 本部）in Blender 5.3.1.

Calibrated to Esri World Imagery z=18 (0.5053 m/px) + 12 real campus photos.
Origin (0, 0, 0) = Main South Gate center (pixel 442, 1024).
+X = East, +Y = North (into campus), +Z = Up.
"""
import math

M_PER_PX = 0.5053
ORIGIN_PX = (442.0, 1024.0)
# Campus axis tilts ~2.80 deg CCW on satellite; rotate CW by DESKEW_RAD to align orthogonally
DESKEW_RAD = math.atan2(46.0, 940.0)
_COS_D = math.cos(DESKEW_RAD)
_SIN_D = math.sin(DESKEW_RAD)


def px_to_xy(px: float, py: float) -> tuple[float, float]:
    """Convert pixel (px, py) on yonghe_north_z18_grid.jpg to deskewed meters (X, Y)."""
    rx = (px - ORIGIN_PX[0]) * M_PER_PX
    ry = (ORIGIN_PX[1] - py) * M_PER_PX
    x = rx * _COS_D + ry * _SIN_D
    y = -rx * _SIN_D + ry * _COS_D
    return (x, y)


def bbox_px_to_m(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float]:
    """Convert satellite pixel bbox [x1, y1, x2, y2] (y1=north, y2=south) to deskewed
    axis-aligned meter bbox (x_min, y_min, x_max, y_max) centered on its true center."""
    cx, cy = px_to_xy(0.5 * (x1 + x2), 0.5 * (y1 + y2))
    w = abs(x2 - x1) * M_PER_PX
    d = abs(y2 - y1) * M_PER_PX
    return (cx - 0.5 * w, cy - 0.5 * d, cx + 0.5 * w, cy + 0.5 * d)


FONTS = {
    "calligraphy": r"C:\Windows\Fonts\simkai.ttf",
    "plaque": r"C:\Windows\Fonts\Source Han Serif SC Heavy (TrueType).ttf",
    "slogan": r"C:\Windows\Fonts\msyhbd.ttc",
}

# Explicit stepped elevation layers (m) to prevent Z-fighting in Cycles
ELEV = {
    "pond_bed": -0.90,
    "water": -0.25,
    "road": -0.15,
    "ground": 0.00,
    "lawn": 0.02,
    "plaza": 0.04,
    "track": 0.06,
    "marking": 0.078,
}

BUILDING_NAMES = {
    "center": "德馨楼",
    "w1": "慧馨楼",
    "e1": "智馨楼",
    "w2": "永馨楼",
    "e2": "致馨楼",
    "w3": "知理楼",
    "e3": "知行楼",
    "ne2": "和馨楼",
}

SIGNAGE_TEXT = {
    "gate_title": "固始永和高级中学",
    "gate_signature": "姜春云题",
    "plaza_motto": "永怀梦想  和衷共济",
    "dexin_slogan_top": "走精品教育之路",
    "dexin_slogan_bottom": "创百年永和名校",
}

# Shadow-corrected z=18 pixel coordinates & architectural parameters
ZONES = {
    "perimeter": {
        "x_min": -178.0,
        "x_max": 78.5,
        "y_min": -2.5,
        "y_max": 480.0,
        "wall_h": 2.4,
    },
    "south_road": {
        "x_min": -220.0,
        "x_max": 140.0,
        "y_min": -38.0,
        "y_max": -10.0,
    },
    "gate": {
        "sign_wall_px": (396, 1020, 422, 1028),
        "opening_px": (422, 1018, 464, 1030),
        "guardhouse_px": (464, 1012, 488, 1028),
        "pool_px": (434, 982, 456, 1004),
        "hedge_island_px": (434, 934, 454, 978),
        "heart_west_px": (316, 944, 392, 1006),
        "heart_east_px": (500, 946, 586, 1016),
        "plaza_px": (406, 848, 474, 902),
        "flagpole_px": (440, 884),
    },
    "main_complex": {
        # Symmetrical deskewed coordinates locked to satellite center X=0.0
        "dexin_core_x": (-13.5, 13.5),
        "dexin_y": (89.0, 115.0),
        "dexin_floors": 6,
        "dexin_floor_h": 3.85,
        "dome_radius": 4.3,
        "glass_link_w": 5.5,
        "wing_floor_h": 3.80,
        "wing_floors": 5,
        # Row 1: 慧馨楼 (W) & 智馨楼 (E)
        "w1": (-74.5, 64.5, -19.0, 80.5),
        "e1": (19.0, 64.5, 74.5, 80.5),
        # Row 2: 永馨楼 (W) & 致馨楼 (E)
        "w2": (-74.5, 105.5, -19.0, 120.5),
        "e2": (19.0, 105.5, 74.5, 120.5),
        # Row 3: 知理楼 (W) & 知行楼 (E)
        "w3": (-74.5, 145.5, -15.5, 160.5),
        "e3": (15.5, 145.5, 74.5, 160.5),
    },
    "sports_west": {
        "track_px": (110, 462, 252, 736),
        "infield_px": (136, 526, 228, 666),
        "rostrum_px": (82, 570, 108, 615),
        "sw_plaza_px": (88, 742, 266, 898),
        "sw_hall_px": (100, 944, 276, 998),
    },
    "ne_halls": {
        "ne1_canteen_px": (454, 496, 560, 598),
        "ne2_hexin_px": (444, 344, 554, 452),
        "ne3_south_bar_px": (408, 286, 550, 326),
        "ne4_green_court_px": (404, 198, 546, 280),
        "ne5_north_bar_px": (402, 142, 542, 184),
    },
    # 7 Central-North dorm bars (shadow-corrected roof boxes, south -> north)
    "dorms_cn": [
        (274, 570, 404, 604),
        (270, 502, 404, 534),
        (264, 424, 402, 456),
        (258, 350, 398, 384),
        (252, 286, 396, 316),
        (246, 224, 392, 254),
        (238, 162, 388, 194),
    ],
    # 5 Far-NW dorm bars (north of track, south -> north)
    "dorms_nw": [
        (76, 424, 228, 452),
        (74, 362, 222, 392),
        (72, 298, 218, 328),
        (70, 234, 214, 264),
        (68, 170, 210, 200),
    ],
    "north_perimeter_bar_px": (68, 82, 550, 128),
}
