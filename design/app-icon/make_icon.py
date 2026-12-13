"""Render the Live Wage app icon (light, dark, tinted) at 1024x1024 plus a preview sheet.

The images in Live Wage/LiveWage/Assets.xcassets/AppIcon.appiconset come from this script.
Needs Pillow and the Inter Display Black font (OFL); point FONT at your copy.

usage: python3 make_icon.py <out_dir>
"""

import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

SIZE = 1024
SS = 4                      # supersampling factor
W = SIZE * SS
C = W / 2                   # center
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"

RING_R = 318 * SS           # ring centerline radius
RING_W = 96 * SS            # ring stroke width
PROGRESS = 0.75             # share of the ring that is filled
TICKS = 12
TICK_R = 226 * SS           # tick center radius
TICK_LEN = 26 * SS
TICK_W = 11 * SS


def hex_rgb(h):
    return ((h >> 16) & 255, (h >> 8) & 255, h & 255)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def vertical_gradient(top, bottom):
    col = Image.new("RGB", (1, W))
    for y in range(W):
        col.putpixel((0, y), mix(top, bottom, y / (W - 1)))
    return col.resize((W, W))


def disk(radius, fill, size=W):
    layer = Image.new("L", (size, size), 0)
    ImageDraw.Draw(layer).ellipse((C - radius, C - radius, C + radius, C + radius), fill=255)
    return layer, fill


def arc_mask(start_deg, sweep_deg):
    """Round-capped arc along the ring centerline, clockwise from start (0 = 12 o'clock)."""
    m = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(m)
    box = (C - RING_R - RING_W / 2, C - RING_R - RING_W / 2, C + RING_R + RING_W / 2, C + RING_R + RING_W / 2)
    # PIL angles: 0 = 3 o'clock, clockwise.
    d.arc(box, start_deg - 90, start_deg - 90 + sweep_deg, fill=255, width=RING_W)
    for a in (start_deg, start_deg + sweep_deg):
        t = math.radians(a - 90)
        x, y = C + RING_R * math.cos(t), C + RING_R * math.sin(t)
        d.ellipse((x - RING_W / 2, y - RING_W / 2, x + RING_W / 2, y + RING_W / 2), fill=255)
    return m


def angular_gradient(start_rgb, end_rgb, sweep_deg):
    """Color that runs from start to end clockwise from 12 o'clock over the sweep."""
    small = 512
    img = Image.new("RGB", (small, small))
    px = img.load()
    for y in range(small):
        for x in range(small):
            a = math.degrees(math.atan2(x - small / 2, -(y - small / 2))) % 360
            # Treat the area just before 12 o'clock (the start cap) as the start color.
            t = 0.0 if a > sweep_deg + (360 - sweep_deg) / 2 else min(a / sweep_deg, 1.0)
            px[x, y] = mix(start_rgb, end_rgb, t)
    return img.resize((W, W), Image.BICUBIC)


def ticks(lit_rgb, unlit_rgb, lit_alpha):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(TICKS):
        a = i * 360 / TICKS
        lit = a < PROGRESS * 360 - 1e-6
        t = math.radians(a - 90)
        x0, y0 = C + (TICK_R - TICK_LEN / 2) * math.cos(t), C + (TICK_R - TICK_LEN / 2) * math.sin(t)
        x1, y1 = C + (TICK_R + TICK_LEN / 2) * math.cos(t), C + (TICK_R + TICK_LEN / 2) * math.sin(t)
        color = (*lit_rgb, round(255 * lit_alpha)) if lit else (*unlit_rgb, 255)
        d.line((x0, y0, x1, y1), fill=color, width=TICK_W)
        for x, y in ((x0, y0), (x1, y1)):
            d.ellipse((x - TICK_W / 2, y - TICK_W / 2, x + TICK_W / 2, y + TICK_W / 2), fill=color)
    return layer


def dollar(rgb):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, 330 * SS)
    box = d.textbbox((0, 0), "$", font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    d.text((C - w / 2 - box[0], C - h / 2 - box[1]), "$", font=font, fill=(*rgb, 255))
    return layer


def render(p):
    img = vertical_gradient(hex_rgb(p["bg_top"]), hex_rgb(p["bg_bottom"])).convert("RGBA")

    # Soft shadow under the dial so it lifts off the background.
    if p.get("dial_shadow"):
        sh = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        r = RING_R + RING_W / 2
        ImageDraw.Draw(sh).ellipse((C - r, C - r + 14 * SS, C + r, C + r + 14 * SS), fill=(*hex_rgb(p["dial_shadow"]), 90))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28 * SS)))

    # Dial face and ring track.
    face = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    fd = ImageDraw.Draw(face)
    outer = RING_R + RING_W / 2
    fd.ellipse((C - outer, C - outer, C + outer, C + outer), fill=(*hex_rgb(p["track"]), 255))
    inner = RING_R - RING_W / 2
    fd.ellipse((C - inner, C - inner, C + inner, C + inner), fill=(*hex_rgb(p["face"]), 255))
    img.alpha_composite(face)

    # Progress arc with a gentle glow.
    sweep = PROGRESS * 360
    mask = arc_mask(0, sweep)
    if p.get("glow"):
        glow = Image.new("RGBA", (W, W), (*hex_rgb(p["arc_end"]), 0))
        glow.putalpha(mask.filter(ImageFilter.GaussianBlur(22 * SS)).point(lambda v: round(v * p["glow"])))
        img.alpha_composite(glow)
    arc = angular_gradient(hex_rgb(p["arc_start"]), hex_rgb(p["arc_end"]), sweep).convert("RGBA")
    arc.putalpha(mask)
    img.alpha_composite(arc)

    # Leading-edge highlight: a small bright dot inside the arc's end cap.
    if p.get("head"):
        t = math.radians(sweep - 90)
        x, y = C + RING_R * math.cos(t), C + RING_R * math.sin(t)
        r = 17 * SS
        head = Image.new("RGBA", (W, W), (0, 0, 0, 0))
        ImageDraw.Draw(head).ellipse((x - r, y - r, x + r, y + r), fill=(*hex_rgb(p["head"]), 255))
        img.alpha_composite(head)

    img.alpha_composite(ticks(hex_rgb(p["tick_lit"]), hex_rgb(p["tick"]), p["tick_lit_alpha"]))
    img.alpha_composite(dollar(hex_rgb(p["dollar"])))
    return img.resize((SIZE, SIZE), Image.LANCZOS).convert("RGB")


PALETTES = {
    # App theme: appBackground / ringFill / ringTrack / green / primaryText.
    "light": dict(bg_top=0xFBF7F0, bg_bottom=0xEEE5D7, face=0xFFFCF8, track=0xDDD0BF,
                  arc_start=0x86BC45, arc_end=0x4D7E0F, glow=0.35, head=0xFFFCF8,
                  tick=0xD8CBBB, tick_lit=0x4D7E0F, tick_lit_alpha=0.75, dollar=0x1F1812,
                  dial_shadow=0x8A7A66),
    "dark": dict(bg_top=0x24211E, bg_bottom=0x100F0E, face=0x181A16, track=0x2A3024,
                 arc_start=0xA6D86A, arc_end=0x6FA82A, glow=0.45, head=0xF8F4ED,
                 tick=0x3B4136, tick_lit=0x8CC63F, tick_lit_alpha=0.8, dollar=0xF8F4ED,
                 dial_shadow=0x000000),
    # Grayscale on black: iOS applies the user's tint by luminance.
    "tinted": dict(bg_top=0x000000, bg_bottom=0x000000, face=0x0D0D0D, track=0x2E2E2E,
                   arc_start=0xFFFFFF, arc_end=0xC8C8C8, glow=0.0, head=None,
                   tick=0x3A3A3A, tick_lit=0xD0D0D0, tick_lit_alpha=0.9, dollar=0xFFFFFF),
}

icons = {}
for name, palette in PALETTES.items():
    icons[name] = render(palette)
    icons[name].save(os.path.join(OUT, f"AppIcon-{name}.png"), optimize=True)
    print("wrote", name)


# Preview: each variant on the iOS rounded-square mask, large and at home-screen sizes.
def masked(icon, size):
    im = icon.resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1), radius=size * 4 * 0.2237, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), m.resize((size, size), Image.LANCZOS))
    return out


sheet_w, sheet_h = 1500, 720
sheet = Image.new("RGBA", (sheet_w, sheet_h), (*hex_rgb(0xD9D4CC), 255))
backdrops = [0xEDE8E0, 0x1B1A19, 0x2B2F3A]
for i, name in enumerate(("light", "dark", "tinted")):
    x0 = i * 500
    ImageDraw.Draw(sheet).rectangle((x0, 0, x0 + 500, sheet_h), fill=(*hex_rgb(backdrops[i]), 255))
    icon = icons[name]
    if name == "tinted":  # show it the way iOS would, with a green tint applied by luminance
        gray = icon.convert("L")
        tint = Image.new("RGB", icon.size, hex_rgb(0x8CC63F))
        icon = ImageChops.multiply(tint, Image.merge("RGB", (gray, gray, gray)))
    sheet.alpha_composite(masked(icon, 380), (x0 + 60, 50))
    x = x0 + 60
    for s in (180, 120, 60):
        sheet.alpha_composite(masked(icon, s), (x, 470 + (180 - s) // 2))
        x += s + 30
sheet.convert("RGB").save(os.path.join(OUT, "preview.png"))
print("wrote preview")
