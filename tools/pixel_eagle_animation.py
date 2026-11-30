#!/usr/bin/env python3
"""Generate a looping, code-drawn pixel eagle for a GitHub profile README.

The eagle is assembled from a grid of square cells, then animated frame by
frame: articulated wing flaps, a breathing body, a blinking eye, a swaying
tail, drifting embers, and a light sweep that travels across the feathers.

Run from the project root:
    python tools/pixel_eagle_animation.py

Outputs:
    assets/pixel-eagle.gif
    assets/pixel-eagle-preview.png
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
GIF_OUTPUT = ROOT / "assets" / "pixel-eagle.gif"
PREVIEW_OUTPUT = ROOT / "assets" / "pixel-eagle-preview.png"

# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

GRID_W, GRID_H = 40, 34
CELL = 14
GAP = 2
MARGIN_X, MARGIN_Y = 30, 26
WIDTH = MARGIN_X * 2 + GRID_W * CELL
HEIGHT = MARGIN_Y * 2 + GRID_H * CELL
FRAMES = 40
FRAME_MS = 80

CENTER_X = (GRID_W - 1) / 2  # 19.5

# ---------------------------------------------------------------------------
# Palette — carbon, weathered ivory, Survey Corps steel, and copper.
# ---------------------------------------------------------------------------

PALETTE = {
    "background": (11, 15, 20),
    "background_lift": (16, 22, 30),
    "ivory": (233, 223, 198),
    "ivory_hi": (248, 240, 219),
    "ivory_shadow": (184, 174, 152),
    "steel": (75, 105, 132),
    "steel_light": (124, 159, 187),
    "steel_dark": (42, 61, 79),
    "copper": (185, 122, 76),
    "copper_light": (218, 154, 99),
    "copper_dark": (116, 72, 49),
    "ink": (24, 33, 43),
    "glow": (92, 129, 160),
}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def smoothstep(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def lerp_color(
    a: tuple[int, int, int], b: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    t = clamp(t)
    return tuple(round(a[i] * (1.0 - t) + b[i] * t) for i in range(3))


# ---------------------------------------------------------------------------
# Geometry. Every layer is rasterised onto the same grid so cells can move
# independently without ever leaving the pixel-art vocabulary.
# ---------------------------------------------------------------------------

LEFT_WING = [
    (17, 13), (14, 11), (11, 9), (8, 6), (5, 4), (2, 2), (0, 4),
    (0, 7), (2, 10), (5, 13), (8, 16), (11, 18), (14, 20), (16, 20),
    (18, 17), (18, 14),
]

# Extra cells along the trailing edge turn the wing into a row of primary
# feathers instead of a smooth, leaf-shaped mass.
FEATHER_TIPS_LEFT = [(3, 12), (6, 15), (9, 18), (12, 20), (15, 21)]

BODY = [
    (18, 10), (22, 10), (23, 13), (24, 16), (24, 19), (23, 22),
    (22, 25), (21, 27), (19, 27), (18, 25), (17, 22), (16, 19),
    (16, 16), (17, 13),
]

TAIL = [
    (18, 25), (22, 25), (25, 31), (23, 33), (20, 31), (17, 33), (15, 31),
]

HEAD = [
    (16, 8), (17, 7), (18, 6), (19, 5), (20, 5), (21, 5), (22, 5),
    (23, 6), (24, 8), (24, 10), (23, 12), (21, 13), (19, 12), (17, 10),
]

# Two grid rows keep the beak in proportion; the hooked tip and nostril are
# drawn at sub-cell resolution on top.
BEAK = [(24, 8), (27, 8), (26, 9), (24, 9)]


def mirror(points: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    return [(GRID_W - 1 - x, y) for x, y in points]


def rasterize(points: Iterable[tuple[int, int]]) -> set[tuple[int, int]]:
    mask = Image.new("1", (GRID_W, GRID_H), 0)
    ImageDraw.Draw(mask).polygon(list(points), fill=1)
    return {
        (x, y)
        for y in range(GRID_H)
        for x in range(GRID_W)
        if mask.getpixel((x, y))
    }


WING_LEFT = rasterize(LEFT_WING) | set(FEATHER_TIPS_LEFT)
WING_RIGHT = {(GRID_W - 1 - x, y) for x, y in WING_LEFT}
WINGS = WING_LEFT | WING_RIGHT
BODY_CELLS = rasterize(BODY)
TAIL_CELLS = rasterize(TAIL)
HEAD_CELLS = rasterize(HEAD) | rasterize(BEAK)
TALON_CELLS = {(17, 28), (16, 29), (23, 28), (24, 29)}

# Features drawn at sub-cell resolution on top of the grid.
EYE_CELL = (22, 8)
CHEST_CELLS = {
    (19, 16), (20, 16),
    (18, 17), (19, 17), (20, 17), (21, 17),
    (18, 18), (19, 18), (20, 18), (21, 18),
    (19, 19), (20, 19),
}


def neighbour_count(coord: tuple[int, int], cells: set[tuple[int, int]]) -> int:
    x, y = coord
    return sum(
        (x + dx, y + dy) in cells
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
    )


def wing_color(coord: tuple[int, int], side: int) -> str:
    """Diagonal feather bands that follow the leading edge of each wing."""
    x, y = coord
    if side == 1:  # left wing
        lead = 2.0 + 0.733 * (x - 2)
    else:  # right wing
        lead = 2.0 + 0.733 * ((GRID_W - 1 - x) - 2)

    depth = y - lead
    # Slight deterministic jitter keeps the bands from looking printed.
    jitter = 0.34 * ((x * 7 + y * 5) % 3 - 1)
    band = int((depth + jitter) // 1.8) % 5

    colors = ("steel_light", "ivory", "steel", "ivory_shadow", "steel_dark")
    color = colors[band]

    if depth < 1.25:
        color = "ivory_hi"
    elif depth > 9.5:
        color = "steel_dark"

    # A few copper-tipped flight feathers at the outer edge.
    if abs(x - CENTER_X) > 16.0 and (y + x) % 3 == 0:
        color = "copper"

    if neighbour_count(coord, WINGS) < 4:
        color = "steel_dark" if depth > 1.5 else "steel_light"

    return color


def build_layers() -> dict[str, dict[tuple[int, int], str]]:
    layers: dict[str, dict[tuple[int, int], str]] = {
        "tail": {},
        "wings": {},
        "body": {},
        "talons": {},
        "head": {},
    }

    # Tail: alternating vane stripes, copper at the tips.
    for x, y in TAIL_CELLS:
        color = ("ivory_shadow", "steel", "ivory", "copper_dark")[(x + y) % 4]
        if neighbour_count((x, y), TAIL_CELLS) < 4:
            color = "steel_dark" if y < 30 else "copper"
        if y >= 30 and (x + y) % 3 == 0:
            color = "copper"
        layers["tail"][(x, y)] = color

    # Wings: mirrored feather bands with a bright leading edge.
    tip_cells = set(FEATHER_TIPS_LEFT) | {
        (GRID_W - 1 - x, y) for x, y in FEATHER_TIPS_LEFT
    }
    for x, y in WING_LEFT:
        color = wing_color((x, y), side=1)
        if (x, y) in tip_cells:
            color = "copper" if (x + y) % 2 else "copper_dark"
        layers["wings"][(x, y)] = color
    for x, y in WING_RIGHT:
        color = wing_color((x, y), side=-1)
        if (x, y) in tip_cells:
            color = "copper" if (x + y) % 2 else "copper_dark"
        layers["wings"][(x, y)] = color

    # Body: tapered ivory chest, steel rim, copper shield.
    for x, y in BODY_CELLS:
        color = "ivory"
        if (x + y) % 7 == 0:
            color = "ivory_shadow"
        if y <= 12:
            color = "steel_dark"
        elif y == 13:
            color = "steel"
        if y >= 23:
            color = "ivory_shadow" if (x + y) % 3 else "ivory"
        if (x, y) in CHEST_CELLS:
            if (x, y) in ((19, 18), (20, 18)):
                color = "copper_light"
            elif (x + y) % 2 == 0:
                color = "copper"
            else:
                color = "copper_light"
        if neighbour_count((x, y), BODY_CELLS | HEAD_CELLS) < 4:
            color = "steel_dark"
        layers["body"][(x, y)] = color

    # A dark rim turns the copper chest into a shield rather than a stain.
    for x, y in BODY_CELLS - CHEST_CELLS:
        if any(
            (x + dx, y + dy) in CHEST_CELLS
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        ):
            layers["body"][(x, y)] = "steel_dark"

    # Talons: copper legs with dark claws.
    for coord in TALON_CELLS:
        layers["talons"][coord] = "steel_dark" if coord[1] > 28 else "copper_dark"

    # Head: bright crown, shadowed jaw, and steel brow.
    beak_cells = rasterize(BEAK)
    for x, y in HEAD_CELLS:
        color = "ivory"
        if y <= 7:
            color = "ivory_hi"
        if y >= 11:
            color = "ivory_shadow"
        if y == 10 and x >= 20:
            color = "ivory_shadow"
        if neighbour_count((x, y), HEAD_CELLS | BODY_CELLS) < 4:
            color = "steel_dark"
        if (x, y) in beak_cells:
            color = "copper_light" if y == 8 else "copper"
        layers["head"][(x, y)] = color

    # A heavy brow over the eye gives the profile its scowl.
    for x in range(21, 24):
        layers["head"][(x, 7)] = "steel_dark"
    layers["head"][(23, 9)] = "steel_dark"
    layers["head"][(26, 9)] = "copper_dark"

    return layers


LAYERS = build_layers()


# ---------------------------------------------------------------------------
# Motion
# ---------------------------------------------------------------------------


def wing_weight(gx: int) -> float:
    """0 at the shoulder, 1 at the wingtip; drives the flap amplitude."""
    return smoothstep((abs(gx - CENTER_X) - 4.0) / 14.0)


def transforms(progress: float) -> dict[str, tuple[float, float]]:
    """Per-layer offsets for one frame, in output pixels."""
    phase = 2.0 * math.pi * progress
    flap = math.sin(2.0 * phase)          # two wingbeats per loop
    bob = 3.0 * math.sin(2.0 * phase + 1.1)
    head_dy = bob * 1.15 + 1.4 * math.sin(2.0 * phase + 0.45)
    head_dx = 1.0 * math.sin(2.0 * phase + 0.9)
    tail_dx = 3.0 * math.sin(phase + 0.7)
    return {
        "body": (0.0, bob),
        "head": (head_dx, head_dy),
        "tail": (tail_dx, bob * 0.45),
        "talons": (0.0, bob),
    }


def cell_offset(
    layer: str,
    coord: tuple[int, int],
    progress: float,
    base: dict[str, tuple[float, float]],
) -> tuple[float, float]:
    gx, gy = coord
    phase = 2.0 * math.pi * progress

    if layer == "wings":
        weight = wing_weight(gx)
        flap = math.sin(2.0 * phase)
        bob = 3.0 * math.sin(2.0 * phase + 1.1)
        ripple = 2.4 * math.sin(2.0 * phase - abs(gx - CENTER_X) * 0.52)
        dy = -flap * 12.0 * weight + ripple * weight + bob * (1.0 - weight)
        dx = -math.copysign(1.0, gx - CENTER_X) * flap * 3.5 * weight
        return (round(dx), round(dy))

    dx, dy = base[layer]
    if layer == "tail":
        sway = clamp((gy - 23) / 9.0)
        dx = dx * (0.25 + 0.75 * sway)
        dy = dy + 0.6 * math.sin(phase + gy * 0.35)
    elif layer == "head":
        dy = dy + 0.5 * math.sin(phase + gx * 0.2)
    return (round(dx), round(dy))


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

STATIC_STARS = [
    (58, 74, 2, 0.24), (126, 42, 1, 0.18), (206, 88, 2, 0.20),
    (420, 51, 1, 0.22), (492, 96, 2, 0.17), (566, 61, 1, 0.20),
    (73, 322, 1, 0.16), (145, 438, 2, 0.20), (536, 388, 1, 0.18),
    (588, 456, 2, 0.22), (46, 244, 1, 0.14), (574, 214, 1, 0.16),
]

PARTICLES = [
    # x, y, rise speed (canvas heights per loop), size, colour, sway, phase
    (78, 420, 1, 3, "copper", 8, 0.2),
    (148, 300, 1, 2, "steel_light", 5, 1.4),
    (236, 470, 2, 2, "copper_light", 7, 2.3),
    (312, 360, 1, 3, "copper", 9, 0.8),
    (402, 445, 1, 2, "steel_light", 6, 3.4),
    (478, 292, 2, 3, "copper", 7, 1.9),
    (548, 410, 1, 2, "ivory", 5, 4.2),
    (592, 250, 1, 2, "copper_light", 8, 2.7),
    (92, 176, 2, 2, "steel", 6, 3.9),
    (522, 150, 1, 2, "steel_light", 7, 5.1),
    (352, 118, 1, 2, "copper", 8, 4.7),
    (196, 218, 2, 2, "ivory_shadow", 5, 2.0),
]


def blended(color: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    return lerp_color(PALETTE["background"], color, alpha)


def make_background() -> Image.Image:
    base = Image.new("RGB", (WIDTH, HEIGHT), PALETTE["background"])

    # Soft radial lift behind the eagle. Kept static so GIF delta frames stay
    # small; the motion belongs to the bird, not the wallpaper.
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0 + 8
    for radius, alpha in ((205, 11), (150, 12), (95, 11)):
        gd.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            fill=PALETTE["glow"] + (alpha,),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(45))
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")

    draw = ImageDraw.Draw(base)
    for x, y, size, alpha in STATIC_STARS:
        draw.rectangle(
            (x, y, x + size, y + size),
            fill=blended(PALETTE["steel_light"], alpha),
        )
    return base


def draw_particle(
    draw: ImageDraw.ImageDraw, particle: tuple, progress: float
) -> None:
    x0, y0, speed, size, color_name, sway, phase = particle
    travel = (y0 - progress * speed * (HEIGHT + 80)) % (HEIGHT + 80) - 40
    x = x0 + math.sin(2.0 * math.pi * progress + phase) * sway
    twinkle = 0.5 + 0.5 * math.sin(2.0 * math.pi * progress * 2 + phase)
    alpha = 0.18 + 0.42 * twinkle
    color = blended(PALETTE[color_name], alpha)
    draw.rectangle((x, travel, x + size, travel + size), fill=color)


def draw_cell(
    draw: ImageDraw.ImageDraw,
    coord: tuple[int, int],
    color_name: str,
    offset: tuple[float, float],
    progress: float,
) -> None:
    gx, gy = coord
    dx, dy = offset
    x0 = MARGIN_X + gx * CELL + dx
    y0 = MARGIN_Y + gy * CELL + dy
    x1 = x0 + CELL - GAP
    y1 = y0 + CELL - GAP

    # Traveling light band.
    cell_cx = x0 + CELL / 2
    sweep_x = -90 + (WIDTH + 180) * progress
    distance = abs(cell_cx - sweep_x)
    shimmer = max(0.0, 1.0 - distance / 72.0) * 0.34
    pulse = 0.035 * (0.5 + 0.5 * math.sin(progress * 4 * math.pi + gx * 0.3))
    color = lerp_color(
        PALETTE[color_name], PALETTE["ivory_hi"], min(0.42, shimmer + pulse)
    )

    # Contact shadow, body cell, top-edge catchlight.
    draw.rectangle((x0 + 2, y0 + 3, x1 + 2, y1 + 3), fill=(5, 8, 12))
    draw.rectangle((x0, y0, x1, y1), fill=color)
    if color_name in ("ivory", "ivory_hi", "ivory_shadow", "steel_light", "copper"):
        draw.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=lerp_color(color, PALETTE["ivory_hi"], 0.30))
    draw.point((x0 + 1, y1 - 1), fill=lerp_color(color, PALETTE["ink"], 0.28))


def draw_beak_detail(
    draw: ImageDraw.ImageDraw,
    head_offset: tuple[float, float],
) -> None:
    """Nostril, hooked tip, and catchlight at sub-cell resolution."""
    dx, dy = head_offset

    # Nostril in the upper mandible.
    nx = MARGIN_X + 25 * CELL + dx
    ny = MARGIN_Y + 8 * CELL + dy
    draw.rectangle((nx + 4, ny + 4, nx + 6, ny + 5), fill=PALETTE["copper_dark"])

    # Hook curling below the tip cell.
    hx = MARGIN_X + 26 * CELL + dx
    hy = MARGIN_Y + 9 * CELL + dy
    draw.polygon(
        [(hx + 3, hy + 2), (hx + 10, hy + 4), (hx + 8, hy + 10), (hx + 4, hy + 10)],
        fill=PALETTE["copper_dark"],
    )
    draw.polygon(
        [(hx + 4, hy + 3), (hx + 9, hy + 5), (hx + 7, hy + 8), (hx + 4, hy + 8)],
        fill=PALETTE["copper"],
    )
    draw.point((hx + 5, hy + 4), fill=PALETTE["ivory_hi"])

    # Bright leading edge across the upper mandible.
    bx = MARGIN_X + 24 * CELL + dx
    by = MARGIN_Y + 8 * CELL + dy
    draw.line((bx + 2, by + 2, bx + 4 * CELL - 2, by + 2), fill=PALETTE["ivory_hi"])


def draw_eye(
    draw: ImageDraw.ImageDraw,
    head_offset: tuple[float, float],
    progress: float,
) -> None:
    gx, gy = EYE_CELL
    dx, dy = head_offset
    x0 = MARGIN_X + gx * CELL + dx
    y0 = MARGIN_Y + gy * CELL + dy

    blink = 0.63 <= progress <= 0.70
    if blink:
        draw.rectangle((x0 + 1, y0 + 7, x0 + 10, y0 + 8), fill=PALETTE["ink"])
        draw.line((x0 + 1, y0 + 6, x0 + 10, y0 + 6), fill=PALETTE["copper_dark"])
    else:
        draw.rectangle((x0 + 1, y0 + 2, x0 + 10, y0 + 11), fill=PALETTE["ink"])
        draw.rectangle((x0 + 2, y0 + 4, x0 + 9, y0 + 10), fill=PALETTE["copper"])
        draw.rectangle((x0 + 4, y0 + 6, x0 + 7, y0 + 9), fill=PALETTE["ink"])
        draw.rectangle((x0 + 3, y0 + 4, x0 + 4, y0 + 5), fill=PALETTE["ivory_hi"])


def draw_chest(
    draw: ImageDraw.ImageDraw,
    body_offset: tuple[float, float],
    progress: float,
) -> None:
    pulse = 0.5 + 0.5 * math.sin(4.0 * math.pi * progress)
    dx, dy = body_offset
    cx = MARGIN_X + CENTER_X * CELL + dx + CELL / 2
    cy = MARGIN_Y + 18.5 * CELL + dy
    radius = 3
    color = lerp_color(PALETTE["copper_light"], PALETTE["ivory_hi"], 0.3 + 0.25 * pulse)
    draw.polygon(
        [(cx, cy - radius), (cx + radius, cy), (cx, cy + radius), (cx - radius, cy)],
        fill=color,
    )
    draw.point((cx, cy), fill=PALETTE["ivory_hi"])


DRAW_ORDER = ("tail", "wings", "body", "talons", "head")


def render_frame(frame_index: int) -> Image.Image:
    progress = frame_index / FRAMES
    base = make_background()
    draw = ImageDraw.Draw(base)
    base_offsets = transforms(progress)

    # Back particles.
    for particle in PARTICLES[:6]:
        draw_particle(draw, particle, progress)

    # Cells, back to front.
    for layer in DRAW_ORDER:
        for coord, color_name in LAYERS[layer].items():
            offset = cell_offset(layer, coord, progress, base_offsets)
            draw_cell(draw, coord, color_name, offset, progress)

    # Sub-cell details that sit above the grid.
    draw_chest(draw, base_offsets["body"], progress)
    draw_beak_detail(draw, base_offsets["head"])
    draw_eye(draw, base_offsets["head"], progress)

    # Front particles.
    for particle in PARTICLES[6:]:
        draw_particle(draw, particle, progress)

    return base.convert("P", palette=Image.Palette.ADAPTIVE, colors=160)


def main() -> None:
    GIF_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    frames = [render_frame(i) for i in range(FRAMES)]
    frames[0].save(
        GIF_OUTPUT,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    # A still frame with wings at the top of the upstroke.
    frames[4].convert("RGB").save(PREVIEW_OUTPUT, optimize=True)
    print(f"Created {GIF_OUTPUT} ({GIF_OUTPUT.stat().st_size:,} bytes)")
    print(f"Created {PREVIEW_OUTPUT} ({PREVIEW_OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
