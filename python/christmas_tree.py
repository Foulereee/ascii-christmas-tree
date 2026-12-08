"""A live character-rendered winter scene using NumPy and Tkinter."""

import math
import time

import numpy as np


WIDTH, SCENE_HEIGHT = 576, 688
CELL_W, CELL_H = 6, 8
COLS, ROWS = WIDTH // CELL_W, SCENE_HEIGHT // CELL_H
FPS = 50
PLAYBACK_RATE = 1.24
# The reference has a roughly 0.58-second beat, with accents on the half-beat.
BEAT, GROW_START = 0.58, 1.25
TIER_HEIGHTS = (0.15, 0.55, 0.97, 1.40, 1.84, 2.27, 2.69, 3.08, 3.40, 3.65)
LIGHT_START, STAR_START, MESSAGE_START = 6.47, 11.69, 13.72
MESSAGE = "MERRY CHRISTMAS 2026"

# One five-bit mask for each row of a 5 × 7 character.
GLYPHS = {
    " ": (0, 0, 0, 0, 0, 0, 0), ".": (0, 0, 0, 0, 0, 0, 4),
    ":": (0, 0, 4, 0, 0, 4, 0), "-": (0, 0, 0, 14, 0, 0, 0),
    "+": (0, 0, 4, 14, 4, 0, 0), "*": (0, 4, 21, 14, 21, 4, 0),
    "=": (0, 0, 14, 0, 14, 0, 0), "#": (10, 10, 31, 10, 31, 10, 10),
    "%": (17, 18, 2, 4, 8, 9, 17), "@": (14, 17, 23, 21, 23, 16, 14),
    "&": (12, 18, 20, 8, 21, 18, 13), "x": (0, 0, 0, 17, 10, 4, 10),
    "X": (17, 17, 10, 4, 10, 17, 17), "o": (0, 0, 14, 17, 17, 17, 14),
    "O": (14, 17, 17, 17, 17, 17, 14), "W": (17, 17, 17, 21, 21, 27, 17),
    "M": (17, 27, 21, 21, 17, 17, 17), "A": (14, 17, 17, 31, 17, 17, 17),
    "C": (14, 17, 16, 16, 16, 17, 14), "E": (31, 16, 16, 30, 16, 16, 31),
    "H": (17, 17, 17, 31, 17, 17, 17), "I": (14, 4, 4, 4, 4, 4, 14),
    "R": (30, 17, 17, 30, 20, 18, 17), "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4), "Y": (17, 17, 10, 4, 4, 4, 4),
    "0": (14, 17, 19, 21, 25, 17, 14), "2": (14, 17, 1, 6, 8, 16, 31),
    "6": (6, 8, 16, 30, 17, 17, 14),
}
GLYPH_ID = {char: index for index, char in enumerate(GLYPHS)}
ATLAS = np.zeros((len(GLYPHS), CELL_H, CELL_W), dtype=np.uint8)
ATLAS[:, :7, :5] = (
    (np.array(list(GLYPHS.values()))[:, :, None] >> np.arange(4, -1, -1)) & 1
)

NEEDLES, GARLAND, LIGHT, ORNAMENT, GIFT, SEED = range(6)
GOLD = np.array((251, 207, 100))
STAR_RAYS = ((-90, 89, 0.96), (-57, 76, 0.72), (-125, 77, 0.72),
             (-33, 70, 0.31), (-152, 68, 0.35), (0, 91, 0.44),
             (180, 91, 0.44), (58, 39, 0.24), (120, 38, 0.22))


def ease(progress):
    progress = np.clip(progress, 0, 1)
    return progress * progress * (3 - 2 * progress)


def branch_radius(height):
    return 1.62 * (1 - np.clip(height / 3.65, 0, 1)) ** 0.79


def project(points, angle):
    sine, cosine = math.sin(angle), math.cos(angle)
    x, y, z = points.T
    x, z = x * cosine + z * sine, z * cosine - x * sine
    y = y - 1.85
    up = y * 0.9915 - z * 0.130
    depth = y * 0.130 + z * 0.9915
    magnification = 1230 / (10.2 - depth)
    return WIDTH / 2 + x * magnification, 346 - up * magnification * 0.95, depth


class Points:
    def __init__(self, rng):
        self.rng = rng
        self.positions = []
        self.colors = []
        self.times = []
        self.glyphs = []
        self.materials = []
        self.frost = []
        self.gift_ids = []

    def add(self, points, color, reveal, alphabet, material, frost=0, gift=-1):
        count = len(points)
        self.positions.append(points)
        self.colors.append(np.broadcast_to(color, (count, 3)).copy())
        self.times.append(np.broadcast_to(reveal, (count,)).copy())
        self.glyphs.append(self.rng.choice([GLYPH_ID[c] for c in alphabet], count))
        self.materials.append(np.full(count, material, dtype=np.uint8))
        self.frost.append(np.broadcast_to(frost, (count,)).copy())
        self.gift_ids.append(np.full(count, gift, dtype=np.int8))

    def finish(self):
        self.positions = np.concatenate(self.positions).astype(np.float32)
        self.colors = np.concatenate(self.colors).astype(np.float32)
        self.times = np.concatenate(self.times).astype(np.float32)
        self.glyphs = np.concatenate(self.glyphs)
        self.materials = np.concatenate(self.materials)
        self.frost = np.concatenate(self.frost).astype(np.float32)
        self.gift_ids = np.concatenate(self.gift_ids)
        return self


def add_branches(scene):
    rng = scene.rng
    seed_angle = rng.uniform(0, math.tau, 140)
    seed_radius = rng.uniform(0.015, 0.14, len(seed_angle))
    seed = np.column_stack((
        seed_radius * np.cos(seed_angle),
        rng.normal(0.39, 0.035, len(seed_angle)),
        seed_radius * np.sin(seed_angle),
    ))
    scene.add(seed, (228, 251, 236), GROW_START - 0.10 + seed_radius * 0.47,
              "###*+", SEED)

    greens = ((45, 157, 84), (61, 184, 103), (71, 194, 117))
    for tier, (low, high) in enumerate(zip(TIER_HEIGHTS, TIER_HEIGHTS[1:])):
        beat = GROW_START + tier * BEAT
        span = high - low
        envelope = branch_radius(low) * 0.99
        branch_count = 7 + round(12 * (1 - low / TIER_HEIGHTS[-1]))
        bearings = np.arange(branch_count) * math.tau / branch_count + tier * 0.91
        light_heading = tier * 0.73
        for row, fraction in enumerate((0.34, 0.62, 0.89)):
            # Each outer bough droops from a shorter whorl above it.
            direction = np.repeat(bearings + row * 0.24 + rng.uniform(-0.14, 0.14, branch_count), 86)
            count = len(direction)
            reach = rng.uniform(0.05, 1, count) ** 0.52
            along = reach * envelope * (1 - row * 0.145) * rng.uniform(0.91, 1.09, count)
            fan = np.sin(math.pi * reach)
            spread = rng.normal(0.0, 0.105, count) * envelope * (0.23 + 0.93 * fan)
            thickness = rng.normal(0, 0.032 + envelope * 0.023, count)
            y = low + fraction * span + 0.115 * reach - (0.065 + 0.132 * envelope) * reach**2
            y = np.maximum(y + thickness, 0.14)
            positions = np.column_stack((
                np.cos(direction) * along - np.sin(direction) * spread,
                y,
                np.sin(direction) * along + np.cos(direction) * spread,
            ))
            upper_surface = np.clip(0.52 + thickness * 8.5, 0.24, 1)
            dapple = rng.uniform(0.54, 1.13, count) * (0.81 + 0.28 * upper_surface)
            color = np.asarray(greens[row]) * dapple[:, None]
            sweep = 0.095 * (1 + np.cos(direction - light_heading))
            outward = reach**1.35 * (0.55 + 0.12 * envelope)
            reveal = beat + row * 0.146 + sweep + outward + rng.uniform(-0.028, 0.028, count)
            tips = ease((reach - 0.34) / 0.57)
            frost = 0.22 + 0.77 * tips * upper_surface
            scene.add(positions, color, reveal, "xxXWXoO%o&", NEEDLES, frost)

            # These needle tips share the bough's contour and catch its first flash.
            tip_reach = np.tile(np.linspace(0.37, 1, 17), branch_count)
            tip_direction = np.repeat(bearings + row * 0.24, 17)
            tip_length = tip_reach * envelope * (1 - row * 0.145)
            tip_y = low + fraction * span + 0.125 * tip_reach
            tip_y -= (0.05 + 0.122 * envelope) * tip_reach**2
            tip_y += 0.026 * np.sin(tip_reach * 14 + tip_direction * 3)
            tip_pos = np.column_stack((
                np.cos(tip_direction) * tip_length, tip_y, np.sin(tip_direction) * tip_length,
            ))
            tip_sweep = 0.095 * (1 + np.cos(tip_direction - light_heading))
            tip_reveal = beat + row * 0.146 + tip_sweep + tip_reach**1.35 * (0.55 + 0.12 * envelope)
            scene.add(tip_pos, (84, 185, 125), tip_reveal - 0.075, "+#*x+", NEEDLES, 1.0)

            # Broken rims sit on the whorl at the same height as its outer needles.
            # The upper rim starts half a beat after the first one.
            edge_angle = np.linspace(0, math.tau, branch_count * 21, endpoint=False)
            edge_angle = edge_angle[np.sin(edge_angle * branch_count + row) > -0.72]
            edge_reach = 0.59 + 0.09 * row + 0.035 * np.sin(edge_angle * branch_count)
            edge_radius = edge_reach * envelope * (1 - row * 0.145)
            edge_y = low + fraction * span + 0.125 * edge_reach
            edge_y -= (0.05 + 0.122 * envelope) * edge_reach**2
            edge = np.column_stack((
                edge_radius * np.cos(edge_angle), edge_y, edge_radius * np.sin(edge_angle),
            ))
            edge_sweep = 0.085 * (1 + np.cos(edge_angle - light_heading))
            scene.add(edge, (68, 160, 103), beat + 0.19 + row * BEAT / 4 + edge_sweep,
                      "##+*", NEEDLES, 1.0)

        count = round(640 - tier * 35)
        height = rng.uniform(low, high, count)
        angle = rng.uniform(0, math.tau, count)
        radius = branch_radius(height) * rng.uniform(0.16, 0.72, count)
        center = np.column_stack((radius * np.cos(angle), height, radius * np.sin(angle)))
        interior_reveal = beat + 0.11 + (height - low) / span * 0.29
        scene.add(center, (26, 102, 62), interior_reveal, "x.x+o", NEEDLES, 0.16)


def add_decorations(scene):
    rng = scene.rng
    height = np.linspace(0.19, 3.37, 5000)
    angle = height * math.tau * 1.52 + 0.7
    radius = branch_radius(height) * 1.04 + 0.032
    ribbon = np.column_stack((np.cos(angle) * radius, height, np.sin(angle) * radius))
    ribbon += rng.normal(0, (0.027, 0.039, 0.027), ribbon.shape)
    progress = np.minimum(height / 3.37 * 5.4, 5.4)
    beats = np.floor(progress)
    reveal = LIGHT_START + BEAT * (beats + 0.94 * ease(progress - beats))
    scene.add(ribbon, GOLD * rng.uniform(0.54, 1.12, (len(height), 1)),
              reveal, "+++*=x#", GARLAND)

    bulbs = np.linspace(16, len(height) - 17, 170, dtype=int)
    scene.add(ribbon[bulbs] * np.array((1.012, 1, 1.012)), (255, 227, 151),
              reveal[bulbs] + 0.15, "*+#o", LIGHT)

    palette = np.array(((206, 43, 47), (236, 63, 54), (233, 180, 63)))
    key_light = np.array((-0.45, 0.82, 0.35))
    key_light /= np.linalg.norm(key_light)
    for index, y in enumerate(np.linspace(0.31, 3.00, 21)):
        angle = index * 2.39996 + 0.18
        radius = branch_radius(y) * 1.05
        center = np.array((np.cos(angle) * radius, y, np.sin(angle) * radius))
        points = rng.normal(size=(100, 3))
        points /= np.linalg.norm(points, axis=1, keepdims=True)
        facing = np.clip(points @ key_light, 0, 1)
        points *= rng.uniform(0.083, 0.128)
        light = rng.uniform(0.73, 1.05, len(points)) * (0.57 + 0.50 * facing)
        color = palette[index % len(palette)] * light[:, None]
        sparkle = (0.51 * facing**16)[:, None]
        color = color * (1 - sparkle) + sparkle * (255, 243, 204)
        scene.add(points + center, color, 7.85 + index * 0.112, "oOO@%#", ORNAMENT)


def make_bow(lid, rng):
    theta = np.linspace(0, math.tau, 51, endpoint=False).repeat(5)
    sweep = 0.5 - 0.5 * np.cos(theta)
    width = np.tile(np.linspace(-0.025, 0.025, 5), 51)
    loops = [
        np.column_stack((
            side * 0.185 * sweep + width * 0.43,
            lid + 0.046 + 0.106 * sweep + 0.050 * np.sin(theta),
            width + side * (sweep * 0.038 + 0.024 * np.sin(theta)),
        ))
        for side in (-1, 1)
    ]
    knot = rng.uniform(-1, 1, (85, 3)) * (0.044, 0.027, 0.041)
    knot[:, 1] += lid + 0.054
    u = rng.uniform(0, 1, 110)
    side = rng.choice((-1, 1), len(u))
    tails = np.column_stack((
        side * (0.013 + 0.136 * u) + rng.uniform(-0.019, 0.019, len(u)),
        lid + 0.008 + 0.042 * (1 - u),
        (0.02 + 0.13 * u) * side,
    ))
    return np.vstack((*loops, knot, tails))


def add_gifts(scene):
    rng = scene.rng
    bow_rng = np.random.default_rng(191)
    boxes = (
        (0.13, 1.78, (0.53, 0.50, 0.47), (193, 42, 49), (255, 204, 103)),
        (1.05, 1.78, (0.52, 0.45, 0.53), (197, 40, 48), (249, 241, 216)),
        (2.02, 1.80, (0.48, 0.40, 0.53), (48, 80, 194), (255, 211, 94)),
        (2.96, 1.72, (0.53, 0.55, 0.48), (192, 43, 48), (255, 212, 108)),
        (3.99, 1.79, (0.56, 0.39, 0.46), (172, 127, 30), (255, 224, 125)),
        (5.16, 1.80, (0.46, 0.53, 0.50), (39, 155, 80), (255, 141, 119)),
    )
    centers = []
    ribbons = []
    starts = 9.80 + np.arange(len(boxes), dtype=np.float32) * BEAT / 2
    for index, (heading, distance, size, color, ribbon) in enumerate(boxes):
        count = 1900
        size = np.asarray(size)
        points = rng.uniform(-0.5, 0.5, (count, 3)) * size
        axis = rng.integers(0, 3, count)
        sign = rng.choice((-1, 1), count)
        points[np.arange(count), axis] = size[axis] * sign * 0.5
        x, y, z = points.T
        stripe = ((axis != 0) & (np.abs(x) < 0.045)) | (
            (axis != 2) & (np.abs(z) < 0.045)
        )
        colors = np.where(stripe[:, None], np.asarray(ribbon), np.asarray(color))
        colors = colors * np.where(axis == 1, 1.10, 0.82)[:, None]
        colors *= rng.uniform(0.60, 1.10, (count, 1))
        reveal = starts[index] + (y / size[1] + 0.5) * 0.21 + rng.uniform(0, 0.055, count)
        bow = make_bow(size[1] * 0.5, bow_rng)
        bow_light = bow_rng.uniform(0.78, 1.12, (len(bow), 1))
        bow_color = np.clip(np.asarray(ribbon) * bow_light, 0, 255)
        bow_reveal = starts[index] + 0.21 + np.clip(bow[:, 1] - size[1] * 0.5, 0, None) * 0.61
        x, y, z = np.vstack((points, bow)).T
        yaw = heading + 0.41
        center = (math.cos(heading) * distance, 0.16, math.sin(heading) * distance)
        centers.append(center)
        ribbons.append(ribbon)
        corners = np.column_stack((
            x * math.cos(yaw) + z * math.sin(yaw) + center[0],
            y + size[1] / 2 + center[1],
            z * math.cos(yaw) - x * math.sin(yaw) + center[2],
        ))
        scene.add(corners[:count], colors, reveal, "#%+&X=", GIFT, gift=index)
        scene.add(corners[count:], bow_color, bow_reveal, "*#&+", GIFT, gift=index)
    return np.array(centers, dtype=np.float32), starts, np.array(ribbons, dtype=np.float32)


def make_floor(rng):
    row, column = np.indices((ROWS, COLS), dtype=np.float32)
    horizon = 44
    near = np.clip((row - horizon) / (ROWS - horizon), 0, 1)
    horizon_fade = ease((row - horizon) / 3.4)
    lateral = (column - COLS / 2) / (0.52 + near * 0.74)
    depth = 2.4 / (0.12 + near)

    # Projected ridges bunch up near the horizon and spread toward the viewer.
    ridge = (0.5 + 0.5 * np.cos(depth * 3.9 + np.sin(lateral * 0.17) * 0.22)) ** 1.7
    texture = 0.82 + 0.18 * np.cos(lateral * 0.58 + np.sin(depth * 1.2) * 1.3)
    grain = rng.uniform(0.60, 1.12, near.shape)
    light = np.exp(-((column - 46) / 27) ** 2 - ((row - 66) / 13) ** 2)
    foreground_fade = 1 - 0.15 * ease((near - 0.67) / 0.33)
    value = horizon_fade * foreground_fade * grain * texture
    value *= 49 + 36 * near + 26 * ridge + 24 * light
    occupied = (row > horizon) & (rng.random(near.shape) < 0.87 + 0.08 * near)

    pattern = rng.random(near.shape)
    grid = np.full(near.shape, GLYPH_ID["."], dtype=np.int16)
    grid[pattern > 0.34 - 0.15 * near] = GLYPH_ID["-"]
    grid[pattern > 0.73 - 0.13 * near] = GLYPH_ID["="]
    grid[pattern > 0.94] = GLYPH_ID[":"]
    grid[~occupied] = GLYPH_ID[" "]
    colors = value[:, :, None] * np.array((0.79, 0.90, 1.02), dtype=np.float32)
    phase = lateral * 0.23 + depth * 1.14
    return grid, colors.astype(np.float32), phase


def make_snow(rng):
    layers = np.repeat(np.arange(3), (225, 167, 47))
    count = len(layers)
    speed = np.array((7, 15, 34))[layers] + rng.uniform(0, 17, count)
    depth = np.array((-3.6, -0.85, 2.9))[layers] + rng.uniform(-0.22, 0.72, count)
    brightness = np.array((0.17, 0.28, 0.52))[layers] + rng.uniform(0, 0.47, count)
    return np.column_stack((
        rng.uniform(0, WIDTH, count), rng.uniform(0, SCENE_HEIGHT, count),
        speed, rng.uniform(0, math.tau, count), brightness, depth, layers,
    )).astype(np.float32)


class Renderer:
    def __init__(self):
        rng = np.random.default_rng(2026)
        scene = Points(rng)
        add_branches(scene)
        add_decorations(scene)
        self.gift_centers, self.gift_starts, self.gift_ribbons = add_gifts(scene)
        self.scene = scene.finish()
        self.floor_grid, self.floor_color, self.floor_phase = make_floor(rng)
        floor_y, floor_x = np.ogrid[:ROWS, :COLS]
        self.floor_x = ((floor_x + 0.5) * CELL_W).astype(np.float32)
        self.floor_y = ((floor_y + 0.5) * CELL_H).astype(np.float32)
        from_center = self.floor_x - WIDTH / 2
        self.tree_shadow = np.exp(-(from_center / 147) ** 2 - ((self.floor_y - 559) / 22) ** 2)
        self.tree_glow = np.exp(-(from_center / 159) ** 2 - ((self.floor_y - 573) / 39) ** 2)
        yy, xx = np.ogrid[:SCENE_HEIGHT, :WIDTH]
        ambient = np.exp(-(((xx - WIDTH / 2) / 314) ** 2 + ((yy - 423) / 345) ** 2))
        self.background = (np.array((2, 6, 10)) + ambient[:, :, None] * (2, 4, 5)).astype(np.uint8)
        self.snow = make_snow(rng)
        self.star_x, self.star_y = np.meshgrid(np.arange(COLS), np.arange(ROWS))
        _, star_y, _ = project(np.array([[0, 3.88, 0]]), 0)
        self.star_center_y = float(star_y[0])
        y, x = np.mgrid[-86:45, -91:92].astype(np.float32)
        self.flare_core = np.exp(-0.5 * ((x / 22) ** 2 + (y / 18) ** 2)) * 0.18
        self.rays = []
        for degrees, length, strength in STAR_RAYS:
            angle = math.radians(degrees)
            along = x * math.cos(angle) + y * math.sin(angle)
            across = -x * math.sin(angle) + y * math.cos(angle)
            profile = np.exp(-np.abs(across) / 0.82) * ease(along / 8) * strength
            stripe = 0.192 if degrees == -90 else 0.60
            self.rays.append((length, stripe, along, profile,
                              np.cos(along * 0.26), np.sin(along * 0.26)))
        self.spark_angles = np.linspace(0, math.tau, 11, endpoint=False)

    def shade_floor(self, elapsed, angle):
        shimmer = 0.96 + 0.09 * np.sin(self.floor_phase + elapsed * 0.95)
        tree_weight = ease((elapsed - GROW_START) / 3.3)
        colors = self.floor_color * (shimmer * (1 - 0.30 * tree_weight * self.tree_shadow))[:, :, None]
        warm = ease((elapsed - LIGHT_START) / 2.6) * (0.92 + 0.08 * math.sin(elapsed * 2.2))
        colors += (warm * self.tree_glow)[:, :, None] * (28, 16, 5)
        active = self.gift_starts < elapsed
        centers = self.gift_centers[active]
        x, y, depth = project(centers, angle)
        ages = elapsed - self.gift_starts[active]
        for gx, gy, z, age, tint in zip(x, y, depth, ages, self.gift_ribbons[active]):
            contact = ease(age / 0.46)
            scale = 1 + 0.14 * z
            left = max(0, int((gx - 139 * scale) / CELL_W))
            right = min(COLS, int((gx + 139 * scale) / CELL_W) + 1)
            top = max(0, int((gy - 39 * scale) / CELL_H))
            bottom = min(ROWS, int((gy + 68 * scale) / CELL_H) + 1)
            patch = colors[top:bottom, left:right]
            ox = (self.floor_x[:, left:right] - gx) / scale
            oy = (self.floor_y[top:bottom] - gy) / scale
            shadow = np.exp(-(ox / 29) ** 2 - (oy / 9) ** 2)
            patch *= (1 - 0.25 * contact * shadow)[:, :, None]
            flash = ease(age / 0.22) * (1 - ease((age - 0.23) / 0.57))
            reflection = np.exp(-(ox / 49) ** 2 - ((oy - 13) / 18) ** 2)
            reflected_color = (0.096 * contact * tint) + flash * np.array((26, 29, 30))
            patch += reflection[:, :, None] * reflected_color
        return np.clip(colors, 0, 255).astype(np.uint8)

    def draw_points(self, grid, colors, elapsed, angle):
        scene = self.scene
        visible = (scene.times + 0.045 <= elapsed) & (
            (scene.materials != SEED) | (elapsed < GROW_START + 0.62)
        )
        active = np.flatnonzero(visible)
        age = elapsed - scene.times[active]
        material = scene.materials[active]
        positions = scene.positions[active]
        unfolding = (material == NEEDLES) & (age < BEAT)
        remaining = 1 - ease(age[unfolding] / BEAT)
        positions[unfolding, 0] *= 1 - remaining * 0.22
        positions[unfolding, 2] *= 1 - remaining * 0.22
        positions[unfolding, 1] += remaining * 0.055
        gifts = np.flatnonzero(material == GIFT)
        gift_ids = scene.gift_ids[active[gifts]]
        gift_age = elapsed - self.gift_starts[gift_ids]
        is_entering = gift_age < 0.77
        arriving = gifts[is_entering]
        gift_pos = self.gift_centers[gift_ids[is_entering]]
        entry_age = gift_age[is_entering]
        opening = ease(entry_age / 0.38)
        spring = np.sin(math.pi * np.clip((entry_age - 0.15) / 0.61, 0, 1)) ** 2
        spread = 0.53 + 0.47 * opening + 0.085 * spring
        rise = 0.34 + 0.66 * opening + 0.12 * spring
        scale = np.column_stack((spread, rise, spread))
        positions[arriving] = gift_pos + (positions[arriving] - gift_pos) * scale
        positions[arriving, 1] += 0.085 * spring

        x, y, depth = project(positions, angle)
        col, row = (x / CELL_W).astype(int), (y / CELL_H).astype(int)
        inside = (col >= 0) & (col < COLS) & (row >= 1) & (row < 76)
        active, depth = active[inside], depth[inside]
        cells = row[inside] * COLS + col[inside]
        # A dim new needle shouldn't abruptly occlude a fully lit one.
        age = age[inside]
        settle_depth = (1 - ease(age / 0.28)) * 0.19
        flash = ease((age - 0.03) / 0.13) * (1 - ease((age - 0.25) / 0.54))
        tip = scene.frost[active] == 1
        priority = depth - settle_depth + tip * flash * 0.31
        front_depth = np.full(ROWS * COLS, -np.inf, dtype=priority.dtype)
        np.maximum.at(front_depth, cells, priority)
        front = np.flatnonzero(priority == front_depth[cells])
        nearest = np.full(ROWS * COLS, -1, dtype=int)
        np.maximum.at(nearest, cells[front], front)
        destinations = np.flatnonzero(nearest >= 0)
        foremost = nearest[destinations]
        chosen, z = active[foremost], depth[foremost]
        material = scene.materials[chosen]
        source_color = scene.colors[chosen] * np.clip(0.85 + z[:, None] * 0.16, 0.48, 1.19)

        age = elapsed - scene.times[chosen]
        growing = (material == NEEDLES) & (age < 0.79)
        frost = (flash[foremost[growing]] * scene.frost[chosen[growing]])[:, None]
        source_color[growing] = source_color[growing] * (1 - frost) + frost * (232, 255, 242)
        ribbons = material == GARLAND
        source_color[ribbons] *= (0.93 + 0.14 * np.exp(-((age[ribbons] - 0.48) / 0.30) ** 2))[:, None]
        lights = material == LIGHT
        beat_phase = (elapsed - LIGHT_START) % BEAT
        beat_glow = 0.12 * math.exp(-((beat_phase - 0.12) / 0.085) ** 2)
        source_color[lights] *= (0.85 + beat_glow + 0.15 * np.sin(elapsed * 3.7 + chosen[lights] * 0.26))[:, None]
        seed = material == SEED
        source_color[seed] *= (1 - ease((age[seed] - 0.16) / 0.38))[:, None]
        gift = material == GIFT
        gift_age = elapsed - self.gift_starts[scene.gift_ids[chosen[gift]]]
        shine = ease((gift_age - 0.045) / 0.16) * (1 - ease((gift_age - 0.30) / 0.49))
        sheen = (0.80 + 0.20 * np.sin(chosen[gift] * 1.77) ** 2)[:, None]
        white = (238, 248, 255) * sheen
        shine = shine[:, None]
        source_color[gift] = source_color[gift] * (1 - shine) + white * shine
        fade_times = np.array((0.27, 0.52, 0.57, 0.56, 0.18, 0.125))
        source_color *= ease(age / fade_times[material])[:, None]
        grid.flat[destinations] = scene.glyphs[chosen]
        colors.reshape(-1, 3)[destinations] = np.clip(source_color, 0, 255).astype(np.uint8)
        return front_depth.reshape(ROWS, COLS)

    def draw_gift_sparks(self, grid, colors, elapsed, angle):
        ages = elapsed - self.gift_starts
        for index in np.flatnonzero((ages > 0.12) & (ages < 0.73)):
            age = ages[index]
            direction = self.spark_angles + index * 0.8
            travel = ease((age - 0.12) / 0.61)
            spread = 0.23 + 0.28 * travel
            sparks = np.column_stack((
                np.sin(direction) * spread,
                0.38 + 0.15 * np.cos(direction * 2) + 0.22 * travel,
                np.cos(direction) * spread,
            )) + self.gift_centers[index]
            x, y, depth = project(sparks, angle)
            col, row = (x / CELL_W).astype(int), (y / CELL_H).astype(int)
            in_view = (col >= 0) & (col < COLS) & (row >= 0) & (row < 75)
            in_view &= (depth > -0.29) | (np.abs(x - WIDTH / 2) > 162)
            row, col = row[in_view], col[in_view]
            clear = grid[row, col] == self.floor_grid[row, col]
            row, col = row[clear], col[clear]
            glow = ease((age - 0.12) / 0.11) * (1 - ease((age - 0.30) / 0.43))
            grid[row, col] = GLYPH_ID["*"]
            colors[row, col] = np.asarray((174, 207, 221)) * glow

    def draw_star(self, grid, colors, elapsed):
        if elapsed < STAR_START:
            return
        x = (self.star_x + 0.42) * CELL_W - WIDTH / 2
        y = (self.star_y + 0.44) * CELL_H - self.star_center_y
        theta = np.arange(10) * math.pi / 5 - math.pi / 2
        radius = np.where(np.arange(10) % 2 == 0, 33, 14)
        star_age = elapsed - STAR_START
        reveal = float(ease(star_age / 0.19))
        opening = 0.61 + 0.39 * ease(star_age / 0.49)
        vx, vy = np.cos(theta) * radius * opening, np.sin(theta) * radius * opening
        inside = np.zeros_like(x, dtype=bool)
        for index in range(10):
            prev = index - 1
            hit = (vy[index] > y) != (vy[prev] > y)
            if vy[index] != vy[prev]:
                boundary = vx[index] + (y - vy[index]) * (vx[prev] - vx[index]) / (vy[prev] - vy[index])
                inside ^= hit & (x < boundary)
        warm = ease((star_age - 0.35) / 0.63)
        tint = np.array((241, 251, 255)) * (1 - warm) + np.array((255, 218, 104)) * warm
        glow = (0.96 - 0.10 * warm + 0.065 * np.sin(elapsed * 3.8 + x[inside] * 0.1)) * reveal
        star_chars = [GLYPH_ID[c] for c in "**+#@"]
        grid[inside] = np.asarray(star_chars)[(self.star_x[inside] + self.star_y[inside] * 3) % len(star_chars)]
        colors[inside] = np.clip(glow[:, None] * tint, 0, 255)

    def draw_star_flare(self, image, elapsed):
        age = elapsed - STAR_START
        if not 0 < age < 1.16:
            return
        burst = ease(age / 0.14) * (1 - ease((age - 0.26) / 0.90))
        rise = ease(age / 0.42)
        light = self.flare_core.copy()
        phase_cos, phase_sin = math.cos(age * 12), math.sin(age * 12)
        for length, stripe, along, profile, cosine, sine in self.rays:
            tip = 12 + length * rise
            tail = 1 - ease((along - tip + 24) / 24)
            wave = (cosine * phase_cos + sine * phase_sin) ** 2
            stripe_strength = 1 - stripe + stripe * wave * wave * wave
            np.maximum(light, profile * tail * stripe_strength, out=light)
        center_x, center_y = WIDTH // 2, round(self.star_center_y)
        region = image[center_y - 86:center_y + 45, center_x - 91:center_x + 92]
        glow = (light[:, :, None] * burst * (222, 233, 240)).astype(np.uint8)
        np.maximum(region, glow, out=region)

    def draw_message(self, grid, colors, elapsed):
        if elapsed < MESSAGE_START:
            return
        row, start = 76, (COLS - 2 * len(MESSAGE)) // 2
        age = elapsed - MESSAGE_START
        band = slice(start - 2, start + 2 * len(MESSAGE) + 2)
        colors[row, band] = colors[row, band] * (1 - 0.93 * ease(age / 0.42))
        palette = np.array(((215, 92, 84), (244, 191, 104), (121, 213, 165)))
        count = min(len(MESSAGE), int(age * 13) + 1)
        for index, char in enumerate(MESSAGE[:count]):
            col = start + 2 * index
            grid[row, col] = GLYPH_ID[char]
            colors[row, col] = palette[(index // 2) % 3] * ease((age - index / 13) / 0.36)

    def draw_snow(self, image, depth_grid, elapsed):
        x, y, speed, phase, luminance, depth, layer = self.snow.T
        breeze = np.sin(elapsed * (0.79 + 0.23 * layer) + phase)
        x = (x + elapsed * (2.8 + speed * 0.16) + breeze * (2.5 + 3.5 * layer)) % WIDTH
        y = (y + elapsed * speed) % SCENE_HEIGHT
        base_x, base_y = x.astype(int), y.astype(int)
        visible = depth > depth_grid[base_y // CELL_H, base_x // CELL_W]
        twinkle = (0.70 + 0.30 * np.sin(elapsed * 2.35 + phase) ** 2) * luminance
        glow = twinkle[:, None] * (215, 233, 251)
        frac_x, frac_y = x - base_x, y - base_y
        for dx, dy, weight in (
            (0, 0, (1 - frac_x) * (1 - frac_y)), (1, 0, frac_x * (1 - frac_y)),
            (0, 1, (1 - frac_x) * frac_y), (1, 1, frac_x * frac_y),
        ):
            sx, sy = base_x + dx, base_y + dy
            keep = visible & (sx < WIDTH) & (sy < SCENE_HEIGHT)
            weighted = (glow[keep] * np.sqrt(weight[keep])[:, None]).astype(np.uint8)
            np.maximum.at(image, (sy[keep], sx[keep]), weighted)

        bright = visible & (layer >= 1) & (twinkle > 0.54)
        px, py = np.rint(x[bright]).astype(int), np.rint(y[bright]).astype(int)
        tint, close = glow[bright], layer[bright] == 2
        for dx, dy, amount in ((1, 0, 0.68), (-1, 0, 0.68), (0, 1, 0.68), (0, -1, 0.68),
                               (2, 0, 0.34), (-2, 0, 0.34), (0, 2, 0.35), (0, -2, 0.35)):
            sx, sy = px + dx, py + dy
            keep = (sx >= 0) & (sx < WIDTH) & (sy >= 0) & (sy < SCENE_HEIGHT)
            if abs(dx) + abs(dy) == 2:
                keep &= close
            np.maximum.at(image, (sy[keep], sx[keep]), (tint[keep] * amount).astype(np.uint8))

    def render(self, elapsed):
        angle = elapsed * math.radians(18)
        grid = self.floor_grid.copy()
        colors = self.shade_floor(elapsed, angle)
        depth_grid = self.draw_points(grid, colors, elapsed, angle)
        self.draw_gift_sparks(grid, colors, elapsed, angle)
        self.draw_star(grid, colors, elapsed)
        self.draw_message(grid, colors, elapsed)

        lit = np.einsum("ijxy,ijc->ixjyc", ATLAS[grid], colors, order="C")
        lit = lit.reshape(SCENE_HEIGHT, WIDTH, 3)
        image = np.maximum(self.background, lit)
        halo = lit >> 2
        np.maximum(image[1:], lit[:-1] // 3, out=image[1:])
        np.maximum(image[:-1], halo[1:], out=image[:-1])
        np.maximum(image[:, 1:], halo[:, :-1], out=image[:, 1:])
        np.maximum(image[:, :-1], halo[:, 1:], out=image[:, :-1])
        self.draw_star_flare(image, elapsed)
        self.draw_snow(image, depth_grid, elapsed)
        return image


class Window:
    def __init__(self):
        import tkinter as tk

        root = tk.Tk()
        root.title("Christmas Tree · ASCII Winter")
        root.configure(bg="#080f17")
        root.resizable(False, False)
        screen_width, screen_height = root.winfo_screenwidth(), root.winfo_screenheight()
        scale = min(1.0, (screen_height - 100) / SCENE_HEIGHT, (screen_width - 60) / WIDTH)
        width, scene_height = round(WIDTH * scale), round(SCENE_HEIGHT * scale)
        x = (screen_width - width) // 2
        y = max(10, (screen_height - scene_height) // 2 - 12)
        root.geometry(f"{width}x{scene_height}+{x}+{y}")
        self.root = root
        self.width, self.scene_height = width, scene_height
        self.source_rows = np.minimum((np.arange(scene_height) / scale).astype(int), SCENE_HEIGHT - 1)
        self.source_cols = np.minimum((np.arange(width) / scale).astype(int), WIDTH - 1)
        self.renderer = Renderer()

        canvas = tk.Canvas(root, width=width, height=scene_height, bg="#03070b",
                           borderwidth=0, highlightthickness=0)
        canvas.pack()
        self.photo = tk.PhotoImage(width=width, height=scene_height)
        canvas.create_image(0, 0, image=self.photo, anchor="nw")
        self.elapsed = 0.0
        self.paused = False
        self.last_frame = time.perf_counter()
        self.next_frame = self.last_frame
        root.bind("<space>", self.toggle_pause)
        root.bind("<KeyPress-r>", self.replay)
        root.bind("<KeyPress-R>", self.replay)
        root.bind("<Escape>", lambda _: root.destroy())
        self.frame()

    def toggle_pause(self, _):
        self.paused = not self.paused
        self.last_frame = time.perf_counter()
        self.next_frame = self.last_frame
        return "break"

    def replay(self, _):
        self.elapsed = 0.0
        self.paused = False
        self.last_frame = time.perf_counter()
        self.next_frame = self.last_frame
        return "break"

    def frame(self):
        start = time.perf_counter()
        delta, self.last_frame = start - self.last_frame, start
        if not self.paused:
            self.elapsed += min(delta, 0.2) * PLAYBACK_RATE
            image = self.renderer.render(self.elapsed)
            if self.width != WIDTH or self.scene_height != SCENE_HEIGHT:
                image = image[self.source_rows[:, None], self.source_cols[None, :]]
            header = f"P6 {self.width} {self.scene_height} 255\n".encode("ascii")
            self.photo.configure(data=header + image.tobytes(), format="PPM")
        self.next_frame = max(self.next_frame + 1 / FPS, start)
        delay = max(1, round((self.next_frame - time.perf_counter()) * 1000))
        self.root.after(delay, self.frame)


if __name__ == "__main__":
    Window().root.mainloop()
