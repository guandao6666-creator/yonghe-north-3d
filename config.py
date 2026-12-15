"""Master sub-meter coordinate blueprint, fonts, elevations, and signage config
for 固始县永和高级中学（北永和 / 本部）in Blender 5.3.1.

Calibrated to Esri World Imagery z=18 (0.5053 m/px) + 12 campus photos
+ 4m10s full-campus aerial drone video (share_1523da89541910cbef4de66c5f9b7d77.mp4).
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

# 100% verified from aerial drone footage gold facade plaques
BUILDING_NAMES = {
    "center": "德馨楼",
    "w1": "慧馨楼",
    "e1": "智馨楼",
    "w2": "和馨楼",
    "e2": "永馨楼",
    "w3": "知理楼",
    "e3": "知行楼",
    "north_canteen": "日上餐饮",
}

SIGNAGE_TEXT = {
    "gate_title": "固始永和高级中学",
    "gate_signature": "姜春云题",
    "plaza_motto": "永怀梦想  和衷共济",
    "dexin_slogan_top": "走精品教育之路",
    "dexin_slogan_bottom": "创百年永和名校",
    "road_yield": "礼让行人",
    "sw_study_room": "AI 智能自习室",
    "shop_fascia": "照相 复印 礼品 理发  校史荣誉室",
    "north_canteen": "日上餐饮",
}

# Ground-truthed z=18 pixel coordinates & architectural parameters
ZONES = {
    "perimeter": {
        "x_min": -178.0,
        "x_max": 78.5,
        "y_min": -2.5,
        "y_max_west": 293.0,      # White wall directly north of sports track
        "y_max_center": 381.0,    # North edge of Building C4 (flush with NE3)
        "y_max_east": 452.0,      # North edge behind NE5 East Dorm North
        "x_step_west": -84.0,     # Wall stepping N along west side of Central Dorms
        "x_step_east": 0.0,       # Wall stepping N along west edge of Mini Pitch / NE5
        "wall_h": 2.4,
    },
    "south_road": {
        "x_min": -320.0,
        "x_max": 240.0,
        "y_min": -40.0,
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
        # Row 1: 慧馨楼 (W) & 智馨楼 (E) — turn N into 5F return wings enclosing Flag Plaza
        "w1": (-74.5, 64.5, -19.0, 80.5),
        "e1": (19.0, 64.5, 74.5, 80.5),
        # Row 2: 和馨楼 (W) & 永馨楼 (E) — joined to Row 1 via N-S return wings & Dexin via glass links
        "w2": (-74.5, 105.5, -19.0, 120.5),
        "e2": (19.0, 105.5, 74.5, 120.5),
        # Row 3: 知理楼 (W) & 知行楼 (E) — COMPLETELY FREESTANDING DETACHED WINGS flanking Central Avenue
        "w3": (-74.5, 145.5, -15.5, 160.5),
        "e3": (15.5, 145.5, 74.5, 160.5),
    },
    "sports_west": {
        "track_px": (110, 462, 252, 720),
        "infield_px": (136, 520, 228, 660),
        "rostrum_px": (82, 570, 108, 615),
        # 3 distinct E-W bands of outdoor courts (North -> South)
        "sw_courts_volleyball_px": (88, 725, 266, 775),
        "sw_courts_painted_px": (88, 780, 266, 840),
        "sw_courts_concrete_px": (88, 840, 266, 905),
        "sw_plaza_px": (88, 725, 266, 905),
        # 3F SW Building + Kindergarten playground yard + concrete parking yard west of West Heart Pond
        "sw_hall_px": (92, 912, 276, 986),
        "sw_kindergarten_px": (92, 986, 260, 1020),
        "sw_parking_px": (276, 934, 314, 1018),
    },
    "ne_halls": {
        "parking_lot_px": (424, 608, 566, 685),
        "carport_px": (526, 612, 546, 665),
        "ne1_south_canteen_px": (450, 496, 562, 602),
        "ne_middle_annex_px": (452, 462, 548, 490),
        "ne_east_gate_px": (550, 450, 570, 464),
        "ne2_north_canteen_px": (444, 338, 558, 450),
        "ne3_east_dorm_south_px": (408, 278, 555, 326),
        "ne4_mini_pitch_px": (406, 196, 550, 270),
        "ne5_east_dorm_north_px": (402, 138, 546, 184),
    },
    # North-Central column (West of Central N-S Avenue, South -> North)
    "north_center": {
        # Terraced Campus Shop / History Hall (South 1F terrace + V-stairs, North 2F shop strip)
        "shop_hall_terrace_px": (270, 570, 404, 606),
        "shop_hall_north_px": (270, 544, 404, 570),
        # 3 red-brick student dorms (5F, 4F, 4F) + 1 cream 4F institutional building
        "dorms_cn": [
            {"name": "Dorm_CN_1", "px": (265, 494, 404, 534), "floors": 5, "style": "brick", "roof": "tar", "blue_shed": False},
            {"name": "Dorm_CN_2", "px": (260, 416, 400, 456), "floors": 4, "style": "brick", "roof": "concrete", "blue_shed": False},
            {"name": "Dorm_CN_3", "px": (254, 346, 398, 384), "floors": 4, "style": "brick", "roof": "tar", "blue_shed": True},
            {"name": "Building_C4", "px": (250, 282, 394, 316), "floors": 4, "style": "cream", "roof": "tar", "blue_shed": True},
        ],
    },
}
