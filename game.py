import array
import json
import math
import os
import random
import sys
import pygame

# ==============================================================================
# CONSTANTS & CONFIGURATION
# ==============================================================================
SCREEN_W = 1024
SCREEN_H = 600
FPS = 60
SAVE_FILE = "save_data.json"

# Road projection constants (OutRun / Road Rash style)
ROAD_WIDTH = 2000
SEGMENT_LENGTH = 200
RUMBLE_LENGTH = 3
DRAW_DISTANCE = 220
CAMERA_HEIGHT = 1050
CAMERA_DEPTH = 1 / math.tan(math.radians(84) / 2)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
YELLOW = (255, 215, 0)
RED = (230, 50, 50)
GREEN = (45, 200, 90)
CYAN = (0, 210, 255)
ORANGE = (255, 140, 20)
DARK_GRAY = (30, 32, 38)
MID_GRAY = (70, 74, 85)
LIGHT_GRAY = (180, 185, 195)

# Egyptian Shop Names & Rival Player Names (Latin transliteration for crisp Pygame fonts)
CAIRO_SHOPS = [
    {"name": "KOSHARY EL-TAHRIR", "bg": (185, 35, 35), "fg": (255, 230, 80)},
    {"name": "FOUL EL-GAHSH", "bg": (30, 115, 65), "fg": (255, 255, 255)},
    {"name": "EL-ABD PATISSERIE", "bg": (110, 45, 120), "fg": (255, 215, 0)},
    {"name": "EL-FISHAWY CAFE", "bg": (90, 55, 25), "fg": (255, 225, 150)},
    {"name": "EL-HATY GRILL", "bg": (160, 45, 25), "fg": (255, 255, 255)},
    {"name": "FARGHALY JUICE", "bg": (225, 125, 20), "fg": (255, 255, 255)},
    {"name": "HARRAZ SPICES", "bg": (45, 85, 50), "fg": (255, 215, 100)},
    {"name": "B.LABAN SWEETS", "bg": (25, 95, 185), "fg": (255, 255, 255)},
    {"name": "EL-MALKI DAIRY", "bg": (35, 130, 195), "fg": (255, 245, 180)},
    {"name": "GAD RESTAURANT", "bg": (200, 40, 40), "fg": (255, 255, 255)},
    {"name": "KHAN EL-KHALILI", "bg": (135, 85, 30), "fg": (255, 230, 120)},
    {"name": "CAIRO MOTORS", "bg": (35, 40, 55), "fg": (0, 220, 255)},
]

RIVAL_NAMES = [
    "AHMED", "MAHMOUD", "OMAR", "KARIM", "YOUSSEF", "TAREK",
    "SHADY", "MAZEN", "ZIAD", "MOSTAFA", "HASSAN", "ALI"
]

# ==============================================================================
# 8 DISTINCT MOTORCYCLES (SHOP & STATS)
# ==============================================================================
BIKES = [
    {
        "id": 0, "name": "Street Scout 125", "price": 0,
        "top_speed": 11500, "accel": 4200, "handling": 2.1, "armor": 100, "nitro_cap": 100,
        "primary": (210, 55, 55), "accent": (235, 235, 235), "frame": (50, 50, 55),
    },
    {
        "id": 1, "name": "City Viper 250", "price": 1200,
        "top_speed": 12800, "accel": 4900, "handling": 2.35, "armor": 120, "nitro_cap": 115,
        "primary": (40, 190, 95), "accent": (20, 20, 20), "frame": (60, 65, 70),
    },
    {
        "id": 2, "name": "Cairo Turbo 400", "price": 3200,
        "top_speed": 14200, "accel": 5700, "handling": 2.55, "armor": 145, "nitro_cap": 130,
        "primary": (240, 165, 30), "accent": (30, 35, 65), "frame": (75, 75, 80),
    },
    {
        "id": 3, "name": "Nile Phantom 600", "price": 6500,
        "top_speed": 15600, "accel": 6600, "handling": 2.75, "armor": 170, "nitro_cap": 145,
        "primary": (30, 130, 240), "accent": (200, 240, 255), "frame": (40, 45, 55),
    },
    {
        "id": 4, "name": "Desert Storm 750", "price": 11500,
        "top_speed": 17000, "accel": 7600, "handling": 2.9, "armor": 205, "nitro_cap": 160,
        "primary": (195, 155, 95), "accent": (110, 45, 25), "frame": (55, 45, 35),
    },
    {
        "id": 5, "name": "Apex Interceptor 900", "price": 19000,
        "top_speed": 18500, "accel": 8800, "handling": 3.1, "armor": 235, "nitro_cap": 180,
        "primary": (235, 45, 120), "accent": (255, 255, 255), "frame": (35, 35, 42),
    },
    {
        "id": 6, "name": "Hyperion V4 1000", "price": 30000,
        "top_speed": 20200, "accel": 10000, "handling": 3.3, "armor": 270, "nitro_cap": 200,
        "primary": (145, 65, 245), "accent": (0, 235, 255), "frame": (28, 28, 36),
    },
    {
        "id": 7, "name": "Omega Quantum 1200", "price": 48000,
        "top_speed": 22200, "accel": 11500, "handling": 3.55, "armor": 320, "nitro_cap": 230,
        "primary": (255, 215, 0), "accent": (20, 24, 30), "frame": (250, 250, 255),
    },
]

# ==============================================================================
# PROCEDURAL AUDIO SYNTHESIZER (NO EXTERNAL FILES)
# ==============================================================================
class SoundEngine:
    def __init__(self):
        self.enabled = False
        self.sounds = {}
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.enabled = True
            self._build_sounds()
        except Exception:
            self.enabled = False

    def _make_sound(self, samples):
        arr = array.array("h", samples)
        return pygame.mixer.Sound(buffer=arr)

    def _build_sounds(self):
        sr = 22050
        # Kick / Punch
        n = int(sr * 0.16)
        s = [int(max(-1, min(1, (math.sin(2 * math.pi * max(40, 190 * (1 - (i/sr) * 3.5)) * (i/sr)) + 0.4 * random.uniform(-1, 1)) * math.exp(-(i/sr) * 24))) * 26000) for i in range(n)]
        self.sounds["kick"] = self._make_sound(s)

        # Crash / Knockdown
        n = int(sr * 0.42)
        s = [int(max(-1, min(1, (random.uniform(-1, 1) * 0.75 + math.sin(2 * math.pi * 68 * (i/sr)) * 0.45) * math.exp(-(i/sr) * 7.5))) * 28000) for i in range(n)]
        self.sounds["crash"] = self._make_sound(s)

        # Nitro whoosh
        n = int(sr * 0.25)
        s = [int(max(-1, min(1, (random.uniform(-1, 1) * 0.4 + math.sin(2 * math.pi * (240 + 600 * (i/sr)) * (i/sr)) * 0.3) * math.sin(math.pi * (i/n)))) * 18000) for i in range(n)]
        self.sounds["nitro"] = self._make_sound(s)

        # UI Select / Cash
        n = int(sr * 0.14)
        s = [int(max(-1, min(1, math.sin(2 * math.pi * (660 if (i/sr) < 0.06 else 990) * (i/sr)) * math.exp(-(i/sr) * 14))) * 16000) for i in range(n)]
        self.sounds["coin"] = self._make_sound(s)

        # Engine hum loop
        n = int(sr * 0.12)
        s = [int(max(-1, min(1, 0.5 * math.sin(2 * math.pi * 75 * (i/sr)) + 0.3 * math.sin(2 * math.pi * 150 * (i/sr)) + 0.15 * random.uniform(-1, 1))) * 9000) for i in range(n)]
        self.sounds["engine"] = self._make_sound(s)

    def play(self, name, volume=0.7):
        if self.enabled and name in self.sounds:
            snd = self.sounds[name]
            snd.set_volume(volume)
            snd.play()

# ==============================================================================
# SAVE / LOAD SYSTEM (JSON)
# ==============================================================================
def default_save():
    return {"unlocked_level": 1, "cash": 1500, "owned_bikes": [0], "equipped_bike": 0}

def load_save():
    if not os.path.exists(SAVE_FILE):
        return default_save()
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in default_save().items():
            data.setdefault(k, v)
        return data
    except Exception:
        return default_save()

def write_save(data):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

# ==============================================================================
# 50 PROGRESSIVE LEVELS & THEMES
# ==============================================================================
THEMES = {
    "day": {
        "name": "Cairo Day",
        "sky_top": (48, 130, 215), "sky_bottom": (175, 220, 250),
        "sun_color": (255, 245, 190), "fog": (185, 215, 235),
        "grass_a": (195, 170, 120), "grass_b": (180, 155, 108),
        "road_a": (86, 88, 96), "road_b": (76, 78, 86),
        "rumble_a": (215, 50, 45), "rumble_b": (240, 240, 240),
        "streetlights": False, "window_lit": (110, 145, 175),
        "pyramid_light": (222, 186, 128), "pyramid_dark": (165, 130, 82),
        "tower_c": (195, 190, 180), "mosque_c": (175, 150, 118),
    },
    "sunset": {
        "name": "Nile Sunset",
        "sky_top": (55, 32, 95), "sky_bottom": (245, 125, 65),
        "sun_color": (255, 185, 80), "fog": (235, 145, 95),
        "grass_a": (145, 105, 72), "grass_b": (130, 92, 62),
        "road_a": (72, 68, 78), "road_b": (62, 58, 68),
        "rumble_a": (235, 110, 40), "rumble_b": (245, 235, 220),
        "streetlights": True, "window_lit": (255, 210, 120),
        "pyramid_light": (198, 122, 76), "pyramid_dark": (118, 65, 45),
        "tower_c": (125, 85, 78), "mosque_c": (105, 70, 58),
    },
    "night": {
        "name": "Midnight Cairo",
        "sky_top": (8, 12, 28), "sky_bottom": (28, 36, 68),
        "sun_color": (225, 235, 255), "fog": (25, 32, 55),
        "grass_a": (42, 40, 38), "grass_b": (34, 32, 30),
        "road_a": (45, 48, 56), "road_b": (38, 41, 48),
        "rumble_a": (200, 35, 55), "rumble_b": (180, 185, 200),
        "streetlights": True, "window_lit": (255, 225, 130),
        "pyramid_light": (88, 78, 62), "pyramid_dark": (48, 42, 34),
        "tower_c": (75, 80, 95), "mosque_c": (52, 50, 58),
    },
}

def generate_level_config(level_num):
    rng = random.Random(level_num * 997)
    theme_key = ["day", "sunset", "night"][(level_num - 1) % 3]
    progress = (level_num - 1) / 49.0
    return {
        "level": level_num,
        "theme_key": theme_key,
        "theme": THEMES[theme_key],
        "segments": int(950 + level_num * 32),
        "curve_intensity": 1.6 + progress * 3.8,
        "hill_height": 35 + progress * 65,
        "num_rivals": min(12, 7 + (level_num // 6)),
        "rival_base_speed": 9600 + level_num * 215,
        "rival_aggression": 0.25 + progress * 0.65,
        "reward_1st": 600 + level_num * 260,
        "seed": rng.randint(1, 99999),
    }

# ==============================================================================
# HELPER DRAWING FUNCTIONS (SKYLINE, BUILDINGS, SHOPS & MOTORCYCLES)
# ==============================================================================
_FONT_CACHE = {}

def get_font(size, bold=True):
    key = (size, bold)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = pygame.font.SysFont("consolas", size, bold=bold)
    return _FONT_CACHE[key]

def lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )

def draw_text(surf, text, size, color, x, y, center=False, bold=True):
    font = get_font(size, bold)
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surf.blit(img, rect)
    return rect

def draw_cairo_skyline(surf, horizon_y, sky_offset, theme, time_sec):
    """Draws the Great Pyramids of Giza, Cairo Tower, and Historic Mosques."""
    # Sky gradient
    for y in range(0, max(1, int(horizon_y) + 2), 4):
        t = y / max(1, horizon_y)
        col = lerp_color(theme["sky_top"], theme["sky_bottom"], t)
        pygame.draw.rect(surf, col, (0, y, SCREEN_W, 4))

    # Sun / Moon
    sx = int(SCREEN_W * 0.78 - (sky_offset * 0.25) % SCREEN_W)
    sy = int(horizon_y * 0.34)
    pygame.draw.circle(surf, theme["sun_color"], (sx % SCREEN_W, sy), 38)

    # Parallax wrap offset
    base_x = -int(sky_offset * 1.4) % SCREEN_W

    def draw_pyramids(ox):
        p_light = theme["pyramid_light"]
        p_dark = theme["pyramid_dark"]
        # Khufu (Great Pyramid)
        px = ox + 210
        pw, ph = 240, 145
        pygame.draw.polygon(surf, p_light, [(px, horizon_y - ph), (px - pw // 2, horizon_y), (px + 18, horizon_y)])
        pygame.draw.polygon(surf, p_dark, [(px, horizon_y - ph), (px + 18, horizon_y), (px + pw // 2, horizon_y)])
        # Khafre
        px2, pw2, ph2 = ox + 420, 195, 118
        pygame.draw.polygon(surf, p_light, [(px2, horizon_y - ph2), (px2 - pw2 // 2, horizon_y), (px2 + 12, horizon_y)])
        pygame.draw.polygon(surf, p_dark, [(px2, horizon_y - ph2), (px2 + 12, horizon_y), (px2 + pw2 // 2, horizon_y)])
        # Menkaure
        px3, pw3, ph3 = ox + 565, 120, 70
        pygame.draw.polygon(surf, p_light, [(px3, horizon_y - ph3), (px3 - pw3 // 2, horizon_y), (px3 + 8, horizon_y)])
        pygame.draw.polygon(surf, p_dark, [(px3, horizon_y - ph3), (px3 + 8, horizon_y), (px3 + pw3 // 2, horizon_y)])

    def draw_cairo_tower(ox):
        tx = ox + 760
        th = 195
        tc = theme["tower_c"]
        # Main lattice shaft
        pygame.draw.polygon(surf, tc, [(tx - 16, horizon_y), (tx + 16, horizon_y), (tx + 10, horizon_y - th), (tx - 10, horizon_y - th)])
        # Cross-hatch lines
        for row in range(1, 10):
            ry = horizon_y - int(row * (th / 10))
            pygame.draw.line(surf, lerp_color(tc, BLACK, 0.3), (tx - 13, ry), (tx + 13, ry), 1)
        # Crown / Observation deck
        pygame.draw.rect(surf, lerp_color(tc, WHITE, 0.12), (tx - 20, horizon_y - th - 14, 40, 18), border_radius=4)
        pygame.draw.rect(surf, lerp_color(tc, WHITE, 0.2), (tx - 14, horizon_y - th - 24, 28, 10))
        # Antenna
        pygame.draw.line(surf, tc, (tx, horizon_y - th - 24), (tx, horizon_y - th - 52), 2)
        # Blinking red beacon at top
        if int(time_sec * 2.5) % 2 == 0 or theme["streetlights"]:
            pygame.draw.circle(surf, RED, (tx, horizon_y - th - 52), 4)

    def draw_mosque_silhouette(ox):
        mc = theme["mosque_c"]
        mx = ox + 90
        # Dome
        pygame.draw.circle(surf, mc, (mx, int(horizon_y - 18)), 30)
        pygame.draw.rect(surf, mc, (mx - 36, horizon_y - 26, 72, 26))
        # Minarets
        for dx in (-48, 48):
            pygame.draw.rect(surf, mc, (mx + dx - 5, horizon_y - 95, 10, 95))
            pygame.draw.polygon(surf, mc, [(mx + dx - 7, horizon_y - 95), (mx + dx + 7, horizon_y - 95), (mx + dx, horizon_y - 115)])

    for shift in (base_x - SCREEN_W, base_x, base_x + SCREEN_W):
        draw_pyramids(shift)
        draw_cairo_tower(shift)
        draw_mosque_silhouette(shift)

def draw_roadside_prop(surf, prop, x, y, scale, fog_t, theme):
    """Draws Egyptian urban buildings with named shop signs, lamps, and palm/street trees."""
    ptype = prop["type"]
    w = int(prop["w"] * scale)
    h = int(prop["h"] * scale)
    if w < 2 or h < 2 or x < -w - 120 or x > SCREEN_W + w + 120:
        return

    fog_c = theme["fog"]

    if ptype == "building":
        base_c = lerp_color(prop["color"], fog_c, fog_t)
        side_c = lerp_color(tuple(max(0, c - 32) for c in prop["color"]), fog_c, fog_t)
        bx = int(x - w // 2)
        by = int(y - h)
        pygame.draw.rect(surf, base_c, (bx, by, w, h))
        shade_w = max(2, w // 6)
        pygame.draw.rect(surf, side_c, (bx + w - shade_w, by, shade_w, h))

        # Roof parapet
        parapet_h = max(2, int(h * 0.05))
        pygame.draw.rect(surf, side_c, (bx - 1, by - parapet_h, w + 2, parapet_h))

        # Egyptian Shop Awning & Named Sign on ground floor
        if w > 22 and h > 34:
            shop = prop.get("shop")
            aw_c = lerp_color(prop["awning"], fog_c, fog_t)
            aw_h = max(4, int(h * 0.11))
            aw_y = by + h - aw_h * 2
            pygame.draw.rect(surf, aw_c, (bx, aw_y, w - shade_w, aw_h))

            if shop and w > 68:
                sign_bg = lerp_color(shop["bg"], fog_c, fog_t * 0.85)
                sign_fg = lerp_color(shop["fg"], fog_c, fog_t * 0.6)
                sign_h = max(12, int(h * 0.095))
                sign_y = aw_y - sign_h - 1
                pygame.draw.rect(surf, sign_bg, (bx + 2, sign_y, w - shade_w - 4, sign_h), border_radius=2)
                pygame.draw.rect(surf, sign_fg, (bx + 2, sign_y, w - shade_w - 4, sign_h), 1, border_radius=2)
                font_sz = max(7, min(14, int(w * 0.085)))
                draw_text(surf, shop["name"], font_sz, sign_fg, bx + (w - shade_w) // 2, sign_y + sign_h // 2, center=True)

        # Windows & balconies
        if w > 16 and h > 28:
            win_c = lerp_color(theme["window_lit"], fog_c, fog_t)
            bal_c = lerp_color((90, 82, 74), fog_c, fog_t)
            cols = max(2, min(4, prop["cols"]))
            rows = max(2, min(6, prop["rows"]))
            cell_w = (w - shade_w) / (cols + 0.5)
            cell_h = (h * 0.62) / (rows + 0.4)
            for r in range(rows):
                wy = int(by + h * 0.07 + r * cell_h)
                for c in range(cols):
                    wx = int(bx + cell_w * 0.35 + c * cell_w)
                    ww = max(2, int(cell_w * 0.55))
                    wh = max(2, int(cell_h * 0.58))
                    pygame.draw.rect(surf, win_c, (wx, wy, ww, wh))
                    if r % 2 == 1 and w > 30:
                        pygame.draw.rect(surf, bal_c, (wx - 1, wy + wh - 2, ww + 2, max(2, wh // 3)))

    elif ptype == "lamp":
        pole_w = max(2, int(8 * scale))
        pole_h = max(6, int(340 * scale))
        pole_c = lerp_color((55, 58, 65), fog_c, fog_t)
        pygame.draw.rect(surf, pole_c, (int(x - pole_w // 2), int(y - pole_h), pole_w, pole_h))
        arm_w = max(4, int(55 * scale))
        arm_dir = 1 if prop["offset"] < 0 else -1
        lx = int(x + arm_dir * arm_w)
        ly = int(y - pole_h)
        pygame.draw.line(surf, pole_c, (int(x), ly), (lx, ly), max(1, pole_w // 2))
        if theme["streetlights"]:
            glow_r = max(2, int(22 * scale))
            pygame.draw.circle(surf, lerp_color((255, 235, 150), fog_c, fog_t * 0.5), (lx, ly + 2), glow_r)
        else:
            pygame.draw.circle(surf, lerp_color((210, 210, 200), fog_c, fog_t), (lx, ly + 2), max(2, int(8 * scale)))

    elif ptype == "tree":
        trunk_w = max(2, int(22 * scale))
        trunk_h = max(6, int(130 * scale))
        trunk_c = lerp_color((95, 65, 38), fog_c, fog_t)
        leaf_c = lerp_color((42, 128, 52), fog_c, fog_t)
        pygame.draw.rect(surf, trunk_c, (int(x - trunk_w // 2), int(y - trunk_h), trunk_w, trunk_h))
        r = max(4, int(75 * scale))
        pygame.draw.circle(surf, leaf_c, (int(x), int(y - trunk_h)), r)
        pygame.draw.circle(surf, lerp_color((58, 152, 65), fog_c, fog_t), (int(x - r * 0.3), int(y - trunk_h - r * 0.25)), int(r * 0.65))

def draw_motorcycle(
    surf, x, y, scale, bike_colors,
    steer=0.0, kick_side=0, kick_prog=0.0,
    crashed=False, flash=False, is_player=False, nitro=False,
    rider_name=None, hp_ratio=1.0
):
    if scale <= 0.02:
        return
    w = 90 * scale
    h = 115 * scale
    cx, cy = int(x), int(y)

    if crashed:
        pygame.draw.ellipse(surf, (20, 20, 20), (cx - int(w * 0.7), cy - int(h * 0.12), int(w * 1.4), int(h * 0.22)))
        pygame.draw.rect(surf, bike_colors["primary"], (cx - int(w * 0.5), cy - int(h * 0.26), int(w * 0.9), int(h * 0.2)))
        pygame.draw.circle(surf, (25, 25, 28), (cx + int(w * 0.45), cy - int(h * 0.15)), max(3, int(18 * scale)))
        return

    lean = int(steer * 22 * scale)
    primary = WHITE if flash else bike_colors["primary"]
    accent = bike_colors["accent"]
    frame = bike_colors["frame"]

    # Shadow
    pygame.draw.ellipse(surf, (22, 22, 26), (cx - int(w * 0.58), cy - int(10 * scale), int(w * 1.16), int(22 * scale)))

    # Rear tire
    tire_w = max(6, int(30 * scale))
    tire_h = max(10, int(44 * scale))
    pygame.draw.rect(surf, (18, 18, 22), (cx - tire_w // 2, cy - tire_h, tire_w, tire_h), border_radius=max(2, int(8 * scale)))

    # Exhaust pipes
    ex_w = max(2, int(10 * scale))
    pygame.draw.rect(surf, (130, 135, 145), (cx - int(24 * scale), cy - int(32 * scale), ex_w, int(20 * scale)))
    pygame.draw.rect(surf, (130, 135, 145), (cx + int(24 * scale) - ex_w, cy - int(32 * scale), ex_w, int(20 * scale)))

    # Nitro flame
    if nitro and is_player:
        flame_h = int((26 + random.randint(0, 16)) * scale)
        for ox in (-19, 19):
            fx = cx + int(ox * scale)
            pygame.draw.polygon(surf, CYAN, [(fx - int(6 * scale), cy - int(14 * scale)), (fx + int(6 * scale), cy - int(14 * scale)), (fx, cy + flame_h - int(14 * scale))])
            pygame.draw.polygon(surf, WHITE, [(fx - int(3 * scale), cy - int(14 * scale)), (fx + int(3 * scale), cy - int(14 * scale)), (fx, cy + flame_h * 0.6 - int(14 * scale))])

    # Chassis
    body_pts = [
        (cx - int(28 * scale) + lean // 2, cy - int(28 * scale)),
        (cx + int(28 * scale) + lean // 2, cy - int(28 * scale)),
        (cx + int(22 * scale) + lean, cy - int(66 * scale)),
        (cx - int(22 * scale) + lean, cy - int(66 * scale)),
    ]
    pygame.draw.polygon(surf, primary, body_pts)
    pygame.draw.polygon(surf, frame, body_pts, max(1, int(2 * scale)))

    # Tail light
    pygame.draw.rect(surf, (255, 40, 40), (cx - int(14 * scale) + lean // 2, cy - int(48 * scale), int(28 * scale), max(2, int(8 * scale))))

    # Kick leg
    if kick_side != 0 and kick_prog > 0:
        reach = math.sin(kick_prog * math.pi)
        hip_x = cx + int(kick_side * 16 * scale) + lean
        hip_y = cy - int(58 * scale)
        foot_x = hip_x + int(kick_side * (25 + 68 * reach) * scale)
        foot_y = hip_y + int(12 * scale)
        pygame.draw.line(surf, (35, 38, 48), (hip_x, hip_y), (foot_x, foot_y), max(4, int(13 * scale)))
        pygame.draw.circle(surf, (22, 22, 24), (foot_x, foot_y), max(3, int(9 * scale)))

    # Rider torso
    torso_pts = [
        (cx - int(22 * scale) + lean, cy - int(56 * scale)),
        (cx + int(22 * scale) + lean, cy - int(56 * scale)),
        (cx + int(28 * scale) + lean, cy - int(94 * scale)),
        (cx - int(28 * scale) + lean, cy - int(94 * scale)),
    ]
    pygame.draw.polygon(surf, accent if not is_player else (30, 35, 46), torso_pts)
    pygame.draw.rect(surf, primary, (cx - int(5 * scale) + lean, cy - int(94 * scale), max(2, int(10 * scale)), int(38 * scale)))

    # Handlebars
    hb_y = cy - int(74 * scale)
    pygame.draw.line(surf, (190, 195, 205), (cx - int(34 * scale) + lean, hb_y), (cx + int(34 * scale) + lean, hb_y), max(2, int(5 * scale)))

    # Helmet
    hx = cx + lean
    hy = cy - int(106 * scale)
    hr = max(5, int(17 * scale))
    pygame.draw.circle(surf, primary if is_player else WHITE, (hx, hy), hr)
    pygame.draw.circle(surf, (20, 22, 28), (hx, hy + int(hr * 0.1)), int(hr * 0.72), max(1, int(3 * scale)))

    # Rival Player Name Tag & HP Bar
    if not is_player and rider_name and scale > 0.25:
        tag_y = hy - hr - 16
        bw = max(24, int(56 * scale))
        bh = 5
        pygame.draw.rect(surf, (20, 20, 24), (hx - bw // 2, tag_y, bw, bh))
        hp_c = GREEN if hp_ratio > 0.5 else (YELLOW if hp_ratio > 0.25 else RED)
        pygame.draw.rect(surf, hp_c, (hx - bw // 2, tag_y, int(bw * max(0.0, hp_ratio)), bh))
        if scale > 0.35:
            draw_text(surf, rider_name, max(9, min(14, int(16 * scale))), WHITE, hx, tag_y - 9, center=True)

# ==============================================================================
# MAIN GAME CLASS
# ==============================================================================
class RoadRashGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Cairo Road Rash - Streets of Cairo | Developed by Eng. Omar Mamdouh")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.sound = SoundEngine()
        self.save = load_save()

        self.state = "MENU"  # MENU, LEVEL_SELECT, SHOP, RACE, RESULTS
        self.selected_level = self.save["unlocked_level"]
        self.shop_index = self.save["equipped_bike"]
        self.menu_cursor = 0

        self.segments = []
        self.rivals = []
        self.particles = []
        self.level_cfg = None
        self.player_z = 0.0
        self.player_x = 0.0
        self.speed = 0.0
        self.sky_offset = 0.0
        self.health = 100.0
        self.max_health = 100.0
        self.nitro = 100.0
        self.max_nitro = 100.0
        self.kick_side = 0
        self.kick_timer = 0.0
        self.kick_cooldown = 0.0
        self.hit_flash = 0.0
        self.shake = 0.0
        self.knockdowns = 0
        self.race_time = 0.0
        self.player_rank = 1
        self.race_result = {}
        self.engine_tick = 0.0

    def _build_track(self, cfg):
        self.segments = []
        rng = random.Random(cfg["seed"])
        total = cfg["segments"]
        curve_int = cfg["curve_intensity"]
        hill_h = cfg["hill_height"]

        cur_curve = 0.0
        target_curve = 0.0
        curve_len = 0
        y_prev = 0.0

        for i in range(total + DRAW_DISTANCE + 20):
            if curve_len <= 0:
                target_curve = rng.uniform(-curve_int, curve_int) if (40 < i < total - 60) else 0.0
                curve_len = rng.randint(35, 90)
            curve_len -= 1
            cur_curve += (target_curve - cur_curve) * 0.045

            y_cur = math.sin(i * 0.045) * hill_h * 12 + math.cos(i * 0.022) * hill_h * 8
            if i < 25 or i > total - 25:
                y_cur = 0.0

            props = []
            if i % 12 == 0:
                for side in (-1, 1):
                    props.append({"type": "lamp", "offset": side * 1.18, "w": 60, "h": 340})
            if i % 5 == 0 and i > 10:
                for side in (-1, 1):
                    if rng.random() < 0.78:
                        palette = [(215, 185, 145), (200, 165, 130), (185, 150, 120), (225, 200, 165), (175, 155, 140)]
                        shop = rng.choice(CAIRO_SHOPS) if rng.random() < 0.85 else None
                        props.append({
                            "type": "building",
                            "offset": side * rng.uniform(1.62, 2.45),
                            "w": rng.randint(250, 390),
                            "h": rng.randint(290, 620),
                            "color": rng.choice(palette),
                            "awning": rng.choice([(195, 50, 45), (35, 130, 85), (45, 95, 185), (210, 140, 30)]),
                            "cols": rng.randint(2, 4),
                            "rows": rng.randint(3, 6),
                            "shop": shop,
                        })
                    else:
                        props.append({"type": "tree", "offset": side * rng.uniform(1.35, 1.85), "w": 150, "h": 220})

            self.segments.append({
                "index": i,
                "p1": {"world": {"x": 0, "y": y_prev, "z": i * SEGMENT_LENGTH}},
                "p2": {"world": {"x": 0, "y": y_cur, "z": (i + 1) * SEGMENT_LENGTH}},
                "curve": cur_curve,
                "props": props,
                "color_idx": (i // RUMBLE_LENGTH) % 2,
            })
            y_prev = y_cur

    def start_race(self, level_num):
        self.level_cfg = generate_level_config(level_num)
        self._build_track(self.level_cfg)
        bike = BIKES[self.save["equipped_bike"]]

        self.player_z = 0.0
        self.player_x = 0.0
        self.speed = 0.0
        self.sky_offset = 0.0
        self.max_health = float(bike["armor"])
        self.health = self.max_health
        self.max_nitro = float(bike["nitro_cap"])
        self.nitro = self.max_nitro
        self.kick_side = 0
        self.kick_timer = 0.0
        self.kick_cooldown = 0.0
        self.hit_flash = 0.0
        self.shake = 0.0
        self.knockdowns = 0
        self.race_time = 0.0
        self.particles = []

        self.rivals = []
        rival_palettes = [
            {"primary": (60, 180, 240), "accent": (240, 240, 240), "frame": (40, 40, 45)},
            {"primary": (235, 90, 40), "accent": (30, 30, 35), "frame": (50, 50, 55)},
            {"primary": (160, 75, 225), "accent": (255, 220, 120), "frame": (35, 35, 42)},
            {"primary": (55, 200, 115), "accent": (25, 25, 28), "frame": (42, 46, 50)},
        ]
        n = self.level_cfg["num_rivals"]
        names = RIVAL_NAMES[:]
        random.shuffle(names)
        for i in range(n):
            self.rivals.append({
                "name": names[i % len(names)],
                "x": random.uniform(-0.72, 0.72),
                "z": (i + 1) * SEGMENT_LENGTH * 24 + random.uniform(0, 600),
                "speed": self.level_cfg["rival_base_speed"] * random.uniform(0.86, 1.12),
                "base_speed": self.level_cfg["rival_base_speed"] * random.uniform(0.86, 1.12),
                "hp": 100.0,
                "crashed": False,
                "crash_timer": 0.0,
                "kick_side": 0,
                "kick_timer": 0.0,
                "kick_cd": random.uniform(1.0, 3.0),
                "target_x": random.uniform(-0.7, 0.7),
                "swerve_t": random.uniform(1.0, 3.5),
                "colors": rival_palettes[i % len(rival_palettes)],
                "flash": 0.0,
                "counted_ko": False,
            })
        self.state = "RACE"

    def trigger_kick(self, side):
        if self.kick_cooldown <= 0 and self.state == "RACE":
            self.kick_side = side
            self.kick_timer = 0.28
            self.kick_cooldown = 0.36
            self.sound.play("kick", 0.55)
            for r in self.rivals:
                if r["crashed"]:
                    continue
                dz = r["z"] - self.player_z
                dx = r["x"] - self.player_x
                if -260 < dz < 560:
                    if (side == -1 and -0.68 < dx < -0.05) or (side == 1 and 0.05 < dx < 0.68):
                        r["hp"] -= 52
                        r["x"] += side * 0.42
                        r["flash"] = 0.16
                        self.shake = 10.0
                        self.sound.play("crash", 0.75)
                        self._spawn_sparks(SCREEN_W // 2 + side * 65, SCREEN_H - 135, 14, YELLOW)
                        if r["hp"] <= 0:
                            r["crashed"] = True
                            r["crash_timer"] = 3.2
                            r["speed"] *= 0.2
                            if not r["counted_ko"]:
                                r["counted_ko"] = True
                                self.knockdowns += 1
                            self._spawn_sparks(SCREEN_W // 2 + side * 75, SCREEN_H - 140, 24, ORANGE)

    def _spawn_sparks(self, x, y, count, color):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(80, 320)
            self.particles.append({
                "x": x, "y": y,
                "vx": math.cos(ang) * spd, "vy": math.sin(ang) * spd - 60,
                "life": random.uniform(0.25, 0.55), "color": color,
            })

    def update_race(self, dt):
        bike = BIKES[self.save["equipped_bike"]]
        keys = pygame.key.get_pressed()

        self.race_time += dt
        if self.kick_timer > 0:
            self.kick_timer -= dt
            if self.kick_timer <= 0:
                self.kick_side = 0
        if self.kick_cooldown > 0:
            self.kick_cooldown -= dt
        if self.hit_flash > 0:
            self.hit_flash -= dt
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 32)

        using_nitro = (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] or keys[pygame.K_SPACE]) and self.nitro > 4
        if using_nitro:
            if int(self.race_time * 10) % 4 == 0:
                self.sound.play("nitro", 0.2)
            self.nitro = max(0.0, self.nitro - dt * 38)
            max_spd = bike["top_speed"] * 1.38
            accel = bike["accel"] * 1.75
        else:
            self.nitro = min(self.max_nitro, self.nitro + dt * 7.5)
            max_spd = bike["top_speed"]
            accel = bike["accel"]

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.speed += accel * dt
        elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.speed -= bike["accel"] * 1.5 * dt
        else:
            self.speed -= 2600 * dt

        if abs(self.player_x) > 1.05:
            self.speed -= 5200 * dt
            self.shake = max(self.shake, 2.5)

        self.speed = max(0.0, min(max_spd, self.speed))

        self.engine_tick -= dt
        if self.engine_tick <= 0 and self.speed > 500:
            self.sound.play("engine", min(0.28, 0.08 + (self.speed / max_spd) * 0.18))
            self.engine_tick = max(0.06, 0.15 - (self.speed / max_spd) * 0.08)

        steer_input = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            steer_input = -1.0
        elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            steer_input = 1.0

        speed_ratio = self.speed / max(1.0, bike["top_speed"])
        self.player_x += steer_input * bike["handling"] * speed_ratio * dt

        seg_idx = int(self.player_z / SEGMENT_LENGTH) % len(self.segments)
        cur_seg = self.segments[seg_idx]
        self.player_x -= cur_seg["curve"] * speed_ratio * 0.42 * dt
        self.player_x = max(-1.85, min(1.85, self.player_x))
        self.sky_offset += cur_seg["curve"] * speed_ratio * 18.0 * dt
        self.player_z += self.speed * dt

        rank = 1
        for r in self.rivals:
            if r["flash"] > 0:
                r["flash"] -= dt
            if r["kick_timer"] > 0:
                r["kick_timer"] -= dt
                if r["kick_timer"] <= 0:
                    r["kick_side"] = 0

            if r["crashed"]:
                r["crash_timer"] -= dt
                r["speed"] *= 0.94
                r["z"] += r["speed"] * dt
                if r["crash_timer"] <= 0:
                    r["crashed"] = False
                    r["hp"] = 85.0
                    r["speed"] = r["base_speed"]
            else:
                r["swerve_t"] -= dt
                if r["swerve_t"] <= 0:
                    r["target_x"] = random.uniform(-0.78, 0.78)
                    r["swerve_t"] = random.uniform(1.2, 3.2)
                r["x"] += (r["target_x"] - r["x"]) * 1.4 * dt
                r["z"] += r["speed"] * dt

                dz = r["z"] - self.player_z
                dx = self.player_x - r["x"]
                r["kick_cd"] -= dt
                if r["kick_cd"] <= 0 and -220 < dz < 320 and abs(dx) < 0.58:
                    if random.random() < self.level_cfg["rival_aggression"]:
                        r["kick_side"] = 1 if dx > 0 else -1
                        r["kick_timer"] = 0.25
                        r["kick_cd"] = random.uniform(1.3, 2.8)
                        dmg = max(8, 22 - (bike["armor"] / 40))
                        self.health -= dmg
                        self.hit_flash = 0.22
                        self.shake = 12.0
                        self.player_x += r["kick_side"] * 0.25
                        self.sound.play("crash", 0.65)
                        self._spawn_sparks(SCREEN_W // 2, SCREEN_H - 130, 14, RED)

            if r["z"] > self.player_z:
                rank += 1

        self.player_rank = rank

        for p in self.particles[:]:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 420 * dt
            p["life"] -= dt
            if p["life"] <= 0:
                self.particles.remove(p)

        track_len = self.level_cfg["segments"] * SEGMENT_LENGTH
        if self.health <= 0:
            self._finish_race(knocked_out=True)
        elif self.player_z >= track_len:
            self._finish_race(knocked_out=False)

    def _finish_race(self, knocked_out=False):
        cfg = self.level_cfg
        pos = self.player_rank
        total_racers = cfg["num_rivals"] + 1
        if knocked_out:
            prize = 0
            ko_bonus = self.knockdowns * 80
            status = "WRECKED!"
        else:
            mult = max(0.25, 1.0 - (pos - 1) * 0.16)
            prize = int(cfg["reward_1st"] * mult)
            ko_bonus = self.knockdowns * 150
            status = "FINISHED!"
            if cfg["level"] >= self.save["unlocked_level"] and cfg["level"] < 50:
                self.save["unlocked_level"] = cfg["level"] + 1

        total_earned = prize + ko_bonus
        self.save["cash"] += total_earned
        write_save(self.save)

        self.race_result = {
            "status": status, "pos": pos, "total_racers": total_racers,
            "prize": prize, "ko_bonus": ko_bonus, "total_earned": total_earned,
            "knockdowns": self.knockdowns, "time": self.race_time, "knocked_out": knocked_out
        }
        self.state = "RESULTS"

    def _project(self, p_world, cam_x, cam_y, cam_z):
        dz = p_world["z"] - cam_z
        if dz <= 1:
            return None
        scale = CAMERA_DEPTH / dz
        sx = int(round((SCREEN_W / 2) + (scale * (p_world["x"] - cam_x) * SCREEN_W / 2)))
        sy = int(round((SCREEN_H / 2) - (scale * (p_world["y"] - cam_y) * SCREEN_H / 2)))
        sw = int(round(scale * ROAD_WIDTH * SCREEN_W / 2))
        return sx, sy, sw, scale

    def render_race(self):
        cfg = self.level_cfg
        theme = cfg["theme"]
        horizon_y = SCREEN_H // 2 + 12

        # Draw Cairo Skyline (Pyramids + Cairo Tower + Mosques)
        draw_cairo_skyline(self.screen, horizon_y, self.sky_offset, theme, self.race_time)

        # Ground fill below horizon
        pygame.draw.rect(self.screen, theme["grass_b"], (0, horizon_y, SCREEN_W, SCREEN_H - horizon_y))

        base_idx = int(self.player_z / SEGMENT_LENGTH)
        base_seg = self.segments[base_idx % len(self.segments)]
        cam_y = base_seg["p1"]["world"]["y"] + CAMERA_HEIGHT

        dx = -base_seg["curve"] * ((self.player_z % SEGMENT_LENGTH) / SEGMENT_LENGTH)
        x_acc = 0.0
        max_y = SCREEN_H
        drawn_segments = []

        # Project and draw road segments front-to-back
        for n in range(DRAW_DISTANCE):
            seg = self.segments[(base_idx + n) % len(self.segments)]
            cam_x = self.player_x * ROAD_WIDTH - x_acc
            p1 = self._project(seg["p1"]["world"], cam_x, cam_y, self.player_z)
            p2 = self._project(seg["p2"]["world"], cam_x - dx, cam_y, self.player_z)
            x_acc += dx
            dx += seg["curve"]

            if not p1 or not p2 or p2[1] >= max_y:
                continue

            fog_t = (n / DRAW_DISTANCE) ** 1.6
            c_idx = seg["color_idx"]
            grass_c = lerp_color(theme["grass_a"] if c_idx == 0 else theme["grass_b"], theme["fog"], fog_t)
            road_c = lerp_color(theme["road_a"] if c_idx == 0 else theme["road_b"], theme["fog"], fog_t)
            rumble_c = lerp_color(theme["rumble_a"] if c_idx == 0 else theme["rumble_b"], theme["fog"], fog_t)

            # Grass strip
            pygame.draw.rect(self.screen, grass_c, (0, p2[1], SCREEN_W, p1[1] - p2[1] + 1))

            # Rumble strips
            r1, r2 = int(p1[2] * 1.16), int(p2[2] * 1.16)
            pygame.draw.polygon(self.screen, rumble_c, [(p1[0] - r1, p1[1]), (p1[0] + r1, p1[1]), (p2[0] + r2, p2[1]), (p2[0] - r2, p2[1])])

            # Road asphalt
            pygame.draw.polygon(self.screen, road_c, [(p1[0] - p1[2], p1[1]), (p1[0] + p1[2], p1[1]), (p2[0] + p2[2], p2[1]), (p2[0] - p2[2], p2[1])])

            # Lane dashes
            if c_idx == 0:
                lane_c = lerp_color(WHITE, theme["fog"], fog_t)
                for l_frac in (-0.33, 0.33):
                    lx1 = p1[0] + int(p1[2] * l_frac)
                    lx2 = p2[0] + int(p2[2] * l_frac)
                    lw1 = max(1, int(p1[2] * 0.025))
                    lw2 = max(1, int(p2[2] * 0.025))
                    pygame.draw.polygon(self.screen, lane_c, [(lx1 - lw1, p1[1]), (lx1 + lw1, p1[1]), (lx2 + lw2, p2[1]), (lx2 - lw2, p2[1])])

            drawn_segments.append((seg, p1, fog_t, max_y))
            max_y = p2[1]

        # Back-to-front: Buildings, Shops, Lamps, and Rival Players
        for seg, p1, fog_t, _clip_y in reversed(drawn_segments):
            sx, sy, sw, sc = p1
            sprite_scale = max(0.04, min(2.4, sw / 420.0))

            # Roadside props (Cairo Buildings + Shop Signs)
            for prop in seg["props"]:
                px = sx + int(prop["offset"] * sw)
                draw_roadside_prop(self.screen, prop, px, sy, sprite_scale * 0.72, fog_t, theme)

            # Rivals in this segment
            for r in self.rivals:
                r_seg = int(r["z"] / SEGMENT_LENGTH) % len(self.segments)
                if r_seg == seg["index"] and r["z"] > self.player_z - 150:
                    rx = sx + int(r["x"] * sw)
                    kick_p = (0.25 - r["kick_timer"]) / 0.25 if r["kick_timer"] > 0 else 0.0
                    draw_motorcycle(
                        self.screen, rx, sy, sprite_scale * 1.15, r["colors"],
                        steer=(r["target_x"] - r["x"]) * 0.6,
                        kick_side=r["kick_side"], kick_prog=kick_p,
                        crashed=r["crashed"], flash=(r["flash"] > 0),
                        is_player=False, rider_name=r["name"], hp_ratio=r["hp"] / 100.0
                    )

        # Player motorcycle
        bike = BIKES[self.save["equipped_bike"]]
        keys = pygame.key.get_pressed()
        steer_vis = -1.0 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else (1.0 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0.0)
        using_nitro = (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] or keys[pygame.K_SPACE]) and self.nitro > 4
        kick_p = (0.28 - self.kick_timer) / 0.28 if self.kick_timer > 0 else 0.0
        shake_ox = int(random.uniform(-self.shake, self.shake))
        shake_oy = int(random.uniform(-self.shake, self.shake))

        draw_motorcycle(
            self.screen, SCREEN_W // 2 + shake_ox, SCREEN_H - 42 + shake_oy, 1.38,
            bike, steer=steer_vis, kick_side=self.kick_side, kick_prog=kick_p,
            flash=(self.hit_flash > 0), is_player=True, nitro=using_nitro
        )

        # Sparks / particles
        for p in self.particles:
            pygame.draw.circle(self.screen, p["color"], (int(p["x"]), int(p["y"])), 3)

        # HUD
        self._render_hud(bike)

    def _render_hud(self, bike):
        # Semi-transparent top bar
        hud_surf = pygame.Surface((SCREEN_W, 64), pygame.SRCALPHA)
        hud_surf.fill((12, 16, 24, 175))
        self.screen.blit(hud_surf, (0, 0))

        total_r = self.level_cfg["num_rivals"] + 1
        draw_text(self.screen, f"POS {self.player_rank}/{total_r}", 26, YELLOW, 22, 18)
        draw_text(self.screen, f"LVL {self.level_cfg['level']} - {self.level_cfg['theme']['name'].upper()}", 18, LIGHT_GRAY, 210, 22)
        draw_text(self.screen, f"KO: {self.knockdowns}", 22, ORANGE, 515, 20)
        kmh = int((self.speed / 100.0))
        draw_text(self.screen, f"{kmh} KM/H", 26, CYAN, SCREEN_W - 185, 18)

        # Health & Nitro bars
        pygame.draw.rect(self.screen, DARK_GRAY, (22, 76, 180, 14), border_radius=4)
        hp_w = int(180 * max(0.0, self.health / self.max_health))
        pygame.draw.rect(self.screen, GREEN if hp_w > 70 else RED, (22, 76, hp_w, 14), border_radius=4)
        draw_text(self.screen, "ARMOR", 11, WHITE, 26, 77)

        pygame.draw.rect(self.screen, DARK_GRAY, (22, 98, 180, 12), border_radius=4)
        ni_w = int(180 * max(0.0, self.nitro / self.max_nitro))
        pygame.draw.rect(self.screen, CYAN, (22, 98, ni_w, 12), border_radius=4)
        draw_text(self.screen, "NITRO [SPACE]", 10, BLACK if ni_w > 70 else WHITE, 26, 98)

        # Controls hint
        draw_text(self.screen, "Z / X : KICK LEFT / RIGHT   |   ESC : MENU", 13, LIGHT_GRAY, SCREEN_W // 2, SCREEN_H - 22, center=True)

        # Progress bar
        track_len = self.level_cfg["segments"] * SEGMENT_LENGTH
        prog = min(1.0, self.player_z / track_len)
        pygame.draw.rect(self.screen, DARK_GRAY, (SCREEN_W - 220, 82, 190, 10), border_radius=4)
        pygame.draw.rect(self.screen, YELLOW, (SCREEN_W - 220, 82, int(190 * prog), 10), border_radius=4)
        draw_text(self.screen, f"{int(prog * 100)}%", 11, WHITE, SCREEN_W - 25, 80)

    def render_menu(self):
        draw_cairo_skyline(self.screen, SCREEN_H - 130, pygame.time.get_ticks() * 0.02, THEMES["sunset"], pygame.time.get_ticks() / 1000.0)
        pygame.draw.rect(self.screen, (42, 34, 30), (0, SCREEN_H - 130, SCREEN_W, 130))

        draw_text(self.screen, "CAIRO ROAD RASH", 54, YELLOW, SCREEN_W // 2, 120, center=True)
        draw_text(self.screen, "Pyramids • Cairo Tower • Downtown Shops", 20, WHITE, SCREEN_W // 2, 175, center=True)
        draw_text(self.screen, f"CASH: ${self.save['cash']}   |   BIKE: {BIKES[self.save['equipped_bike']]['name']}", 18, CYAN, SCREEN_W // 2, 225, center=True)

        opts = ["START RACE", "SELECT LEVEL", "BIKE SHOP", "QUIT"]
        for i, label in enumerate(opts):
            c = YELLOW if i == self.menu_cursor else WHITE
            prefix = "> " if i == self.menu_cursor else "  "
            draw_text(self.screen, f"{prefix}{label}", 28, c, SCREEN_W // 2, 300 + i * 52, center=True)

    def render_level_select(self):
        self.screen.fill((22, 26, 36))
        draw_text(self.screen, "SELECT LEVEL (1 - 50)", 38, YELLOW, SCREEN_W // 2, 65, center=True)
        draw_text(self.screen, f"Selected: LEVEL {self.selected_level}   (Unlocked: {self.save['unlocked_level']})", 22, CYAN, SCREEN_W // 2, 125, center=True)
        cfg = generate_level_config(self.selected_level)
        draw_text(self.screen, f"Theme: {cfg['theme']['name']}  |  Rivals: {cfg['num_rivals']}  |  1st Prize: ${cfg['reward_1st']}", 20, WHITE, SCREEN_W // 2, 220, center=True)
        draw_text(self.screen, "LEFT / RIGHT : Change Level   |   ENTER : Race   |   ESC : Back", 18, LIGHT_GRAY, SCREEN_W // 2, SCREEN_H - 80, center=True)

    def render_shop(self):
        self.screen.fill((20, 24, 34))
        b = BIKES[self.shop_index]
        owned = b["id"] in self.save["owned_bikes"]
        equipped = self.save["equipped_bike"] == b["id"]

        draw_text(self.screen, "CAIRO BIKE GARAGE", 38, YELLOW, SCREEN_W // 2, 55, center=True)
        draw_text(self.screen, f"CASH: ${self.save['cash']}", 24, GREEN, SCREEN_W // 2, 102, center=True)
        draw_motorcycle(self.screen, SCREEN_W // 2, 305, 1.45, b, is_player=True)

        draw_text(self.screen, b["name"], 30, WHITE, SCREEN_W // 2, 345, center=True)
        draw_text(self.screen, f"Speed: {b['top_speed']}  |  Accel: {b['accel']}  |  Armor: {b['armor']}", 18, LIGHT_GRAY, SCREEN_W // 2, 385, center=True)
        status = "EQUIPPED" if equipped else ("OWNED (ENTER to Equip)" if owned else f"BUY FOR ${b['price']} (ENTER)")
        draw_text(self.screen, status, 22, CYAN if equipped else (GREEN if owned else YELLOW), SCREEN_W // 2, 435, center=True)
        draw_text(self.screen, "LEFT / RIGHT : Browse   |   ENTER : Action   |   ESC : Back", 16, LIGHT_GRAY, SCREEN_W // 2, SCREEN_H - 55, center=True)

    def render_results(self):
        self.screen.fill((18, 22, 32))
        r = self.race_result
        draw_text(self.screen, r["status"], 52, RED if r["knocked_out"] else YELLOW, SCREEN_W // 2, 110, center=True)
        draw_text(self.screen, f"Position: {r['pos']} / {r['total_racers']}", 28, WHITE, SCREEN_W // 2, 200, center=True)
        draw_text(self.screen, f"Knockdowns (KO): {r['knockdowns']}   (+${r['ko_bonus']})", 24, ORANGE, SCREEN_W // 2, 250, center=True)
        draw_text(self.screen, f"Race Prize: ${r['prize']}", 24, CYAN, SCREEN_W // 2, 295, center=True)
        draw_text(self.screen, f"Total Earned: ${r['total_earned']}", 30, GREEN, SCREEN_W // 2, 355, center=True)
        draw_text(self.screen, "ENTER : Continue   |   ESC : Menu", 18, LIGHT_GRAY, SCREEN_W // 2, SCREEN_H - 80, center=True)

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if self.state == "MENU":
                        if event.key in (pygame.K_UP, pygame.K_w):
                            self.menu_cursor = (self.menu_cursor - 1) % 4
                        elif event.key in (pygame.K_DOWN, pygame.K_s):
                            self.menu_cursor = (self.menu_cursor + 1) % 4
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.sound.play("coin", 0.5)
                            if self.menu_cursor == 0:
                                self.start_race(self.selected_level)
                            elif self.menu_cursor == 1:
                                self.state = "LEVEL_SELECT"
                            elif self.menu_cursor == 2:
                                self.state = "SHOP"
                            else:
                                pygame.quit()
                                sys.exit()

                    elif self.state == "LEVEL_SELECT":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "MENU"
                        elif event.key in (pygame.K_LEFT, pygame.K_a):
                            self.selected_level = max(1, self.selected_level - 1)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            self.selected_level = min(self.save["unlocked_level"], self.selected_level + 1)
                        elif event.key == pygame.K_RETURN:
                            self.start_race(self.selected_level)

                    elif self.state == "SHOP":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "MENU"
                        elif event.key in (pygame.K_LEFT, pygame.K_a):
                            self.shop_index = (self.shop_index - 1) % len(BIKES)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d):
                            self.shop_index = (self.shop_index + 1) % len(BIKES)
                        elif event.key == pygame.K_RETURN:
                            b = BIKES[self.shop_index]
                            if b["id"] in self.save["owned_bikes"]:
                                self.save["equipped_bike"] = b["id"]
                                write_save(self.save)
                                self.sound.play("coin", 0.5)
                            elif self.save["cash"] >= b["price"]:
                                self.save["cash"] -= b["price"]
                                self.save["owned_bikes"].append(b["id"])
                                self.save["equipped_bike"] = b["id"]
                                write_save(self.save)
                                self.sound.play("coin", 0.8)

                    elif self.state == "RACE":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "MENU"
                        elif event.key == pygame.K_z:
                            self.trigger_kick(-1)
                        elif event.key == pygame.K_x:
                            self.trigger_kick(1)

                    elif self.state == "RESULTS":
                        if event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                            self.state = "MENU"

            if self.state == "RACE":
                self.update_race(dt)
                self.render_race()
            elif self.state == "MENU":
                self.render_menu()
            elif self.state == "LEVEL_SELECT":
                self.render_level_select()
            elif self.state == "SHOP":
                self.render_shop()
            elif self.state == "RESULTS":
                self.render_results()

            pygame.display.flip()


if __name__ == "__main__":
    RoadRashGame().run()