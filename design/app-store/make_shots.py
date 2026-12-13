"""Builds App Store screenshot pages for Live Wage as HTML.

Each page recreates an app screen from the SwiftUI source (colors, type
sizes, spacing) inside a generic device frame with a marketing caption.
render.js turns the pages into PNGs at Apple's required pixel sizes.
"""

import json
import math
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

HERE = Path(__file__).resolve().parent
ICON_DIR = HERE / "vendor/lucide-static-0.460.0/package/icons"
FONT = HERE / "vendor/fontsource-variable-nunito-5.1.0/package/files/nunito-latin-wght-normal.woff2"
OUT = HERE / "build/html"

# ---------------------------------------------------------------- sample data

# $85,000 a year, single, New York City, 8-hour days Mon–Fri. These are the
# app's own results for the bundled 2027 tables (LiveWageTaxData2027.json).
TAX_YEAR = 2027
EST = {
    "federalIncomeTax": 9589.50,
    "socialSecurityTax": 5270.00,
    "medicareTax": 1232.50,
    "stateIncomeTax": 3916.30,
    "localIncomeTax": 2859.52,
}
EST["annualNet"] = 85000.0 - sum(EST.values())
EST["netPerSecond"] = EST["annualNet"] / (260 * 8 * 3600)
GROSS = 85000.0
NET = EST["annualNet"]
PER_SEC = EST["netPerSecond"]
DAYS = 260.0
NET_DAILY = NET / DAYS
FICA = EST["socialSecurityTax"] + EST["medicareTax"]
TOTAL_TAX = EST["federalIncomeTax"] + FICA + EST["stateIncomeTax"] + EST["localIncomeTax"]

ELAPSED = 5 * 3600 + 47 * 60 + 12          # 9:00 AM start, screenshot at 2:47:12 PM
DAY_SECONDS = 8 * 3600
EARNED = ELAPSED * PER_SEC
PROGRESS = ELAPSED / DAY_SECONDS

MON = 8 * 3600 * PER_SEC
TUE = (8 * 3600 + 15 * 60) * PER_SEC
WEEK_TOTAL = MON + TUE + EARNED
WEEK_HOURS = 8 + 8.25 + ELAPSED / 3600

SAVINGS_TARGET = 5000.0
SAVINGS_CURRENT = 3742.0
CURRENT_STREAK = 6
BEST_STREAK = 12


def money(value):
    d = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    sign = "-" if d < 0 else ""
    whole, frac = f"{abs(d):.2f}".split(".")
    return f"{sign}${int(whole):,}.{frac}"


def whole_money(value):
    return f"${int(round(value)):,}"


def friendly_rate(value):
    cents = value * 100
    if cents >= 99.5:
        return money(value)
    return f"{cents:.0f}¢" if cents >= 9.995 else f"{cents:.2f}¢"


def per_second_text(value):
    return money(value) if value >= 0.01 else f"${value:.4f}"


def short_duration(seconds):
    seconds = int(round(seconds))
    h, m = seconds // 3600, (seconds % 3600) // 60
    return f"{h}h {m}m" if m else f"{h}h"


def clock(seconds):
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


# ---------------------------------------------------------------- icons

def icon(name, size, color="currentColor", width=2.0, fill=None, extra=""):
    raw = (ICON_DIR / f"{name}.svg").read_text()
    body = raw[raw.index(">", raw.index("<svg")) + 1: raw.rindex("</svg>")]
    fill_attr = fill if fill else "none"
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill_attr}" '
        f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}>{body}</svg>'
    )


def filled(name, size, color):
    return icon(name, size, color, 1.6, fill=color)


def check_circle_filled(size, color):
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24">'
        f'<circle cx="12" cy="12" r="11" fill="{color}"/>'
        f'<path d="M7.2 12.4l3.2 3.1 6.4-6.6" fill="none" stroke="#fff" stroke-width="2.4" '
        f'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


def stop_filled(size, color):
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24">'
        f'<rect x="4" y="4" width="16" height="16" rx="3.5" fill="{color}"/></svg>'
    )


def pause_filled(size, color):
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24">'
        f'<rect x="5" y="3.5" width="5" height="17" rx="1.6" fill="{color}"/>'
        f'<rect x="14" y="3.5" width="5" height="17" rx="1.6" fill="{color}"/></svg>'
    )


def play_filled(size, color):
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24">'
        f'<path d="M7 4.2v15.6c0 .9 1 1.5 1.8 1l12.4-7.8c.7-.4.7-1.5 0-1.9L8.8 3.2C8 2.7 7 3.3 7 4.2z" fill="{color}"/></svg>'
    )


# ---------------------------------------------------------------- theme

T = dict(
    bg="#F7F2EA", surface="#FFFCF8", elevated="#F1EADF", input="#F7F2EA", track="#EDE4D7",
    stroke="#E6DCCF", strong="#D8CBBB", divider="#EFE6DA",
    primary="#1F1812", secondary="#54493D", muted="#6E6255", subtle="#75685A",
    green="#4D7E0F", greenText="#3E6A08", greenSoft="#E4EDD6",
    amber="#B77D12", amberText="#8A5A00", amberSoft="#F6E7C8",
    progress="#E6DCCF", taxBar="#A89A8A",
    stopBg="#F6E1DC", stopText="#A52B22",
    hero="#1F1812", heroTile="#2E2620", heroText="#F8F4ED", heroSecondary="#CFC6B9",
    ringFill="#FFFCF8", ringTrack="#E6DCCF", ringTick="#D8CBBB",
)

CSS = """
@font-face { font-family: 'Rounded'; src: url('FONT_URL') format('woff2'); font-weight: 200 1000; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: Wpx; height: Hpx; overflow: hidden; }
body { font-family: 'Rounded', sans-serif; -webkit-font-smoothing: antialiased; color: %(primary)s;
  background: radial-gradient(120%% 60%% at 50%% 0%%, #FFFDF9 0%%, %(bg)s 55%%, #EFE6DA 100%%); }
.num { font-variant-numeric: tabular-nums; }
.ic { display: block; flex: none; }

/* marketing caption */
.caption { position: absolute; left: 0; right: 0; text-align: center; }
.caption h1 { font-weight: 850; letter-spacing: -0.02em; line-height: 1.08; color: %(primary)s; }
.caption h1 em { font-style: normal; color: %(green)s; }
.caption p { font-weight: 650; color: %(secondary)s; line-height: 1.32; margin: 0 auto; }

/* device */
.device { position: absolute; background: #171513; box-shadow: 0 0 0 2px #3B3631 inset, 0 40px 80px rgba(31,24,18,.22), 0 12px 24px rgba(31,24,18,.14); }
.screen { position: relative; overflow: hidden; background: %(bg)s; }
.statusbar { position: absolute; left: 0; right: 0; top: 0; display: flex; align-items: center; justify-content: space-between;
  font-family: Inter, 'Helvetica Neue', sans-serif; font-weight: 600; color: #000; z-index: 5; }
.island { position: absolute; top: 11px; left: 50%%; transform: translateX(-50%%); width: 124px; height: 36px; border-radius: 20px; background: #000; z-index: 6; }
.sb-right { display: flex; align-items: center; gap: 6px; }
.battery { display: flex; align-items: center; gap: 1px; }
.battery .shell { border: 1.2px solid rgba(0,0,0,.38); border-radius: 4px; padding: 1.5px; }
.battery .level { background: #000; border-radius: 2px; }
.battery .nub { width: 1.6px; height: 4px; background: rgba(0,0,0,.38); border-radius: 0 1px 1px 0; }

.scroll { position: absolute; left: 0; right: 0; overflow: hidden; }
.content { padding: 0 20px 32px; }

/* iPhone tab bar */
.tabbar { position: absolute; left: 0; right: 0; bottom: 0; height: 83px; background: rgba(250,247,242,.94);
  border-top: 0.5px solid rgba(31,24,18,.16); display: flex; justify-content: space-around; padding: 7px 28px 0; z-index: 4; }
.tab { display: flex; flex-direction: column; align-items: center; gap: 3px; width: 90px; font-size: 10px; font-weight: 600; color: #8F8A84; }
.tab.on { color: %(primary)s; }
.home { position: absolute; left: 50%%; bottom: 8px; transform: translateX(-50%%); width: 140px; height: 5px; border-radius: 3px; background: #000; z-index: 6; }

/* iPad floating tab bar */
.ipad-tabs { position: absolute; top: 30px; left: 50%%; transform: translateX(-50%%); display: flex; gap: 2px; padding: 4px;
  border-radius: 999px; background: rgba(236,230,221,.92); box-shadow: 0 1px 0 rgba(255,255,255,.6) inset, 0 0 0 .5px rgba(31,24,18,.12); z-index: 4; }
.ipad-tabs span { padding: 9px 20px; border-radius: 999px; font-size: 15px; font-weight: 650; color: #6E6A66; }
.ipad-tabs span.on { background: #FFFFFF; color: %(primary)s; box-shadow: 0 1px 3px rgba(31,24,18,.12); }

/* app components */
.card { background: %(surface)s; border: 1px solid %(stroke)s; border-radius: 24px; }
.divider { height: 1px; background: %(divider)s; }
.row { display: flex; align-items: center; }
.spacer { flex: 1; }
.label-caps { font-size: 13px; font-weight: 650; text-transform: uppercase; letter-spacing: 1px; color: %(muted)s; }
.btn { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 56px; border-radius: 18px; font-size: 17px; font-weight: 750; width: 100%%; }
.bar { position: relative; border-radius: 999px; background: %(progress)s; overflow: hidden; }
.bar i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; }
.segmented { display: flex; background: rgba(118,118,128,.12); border-radius: 9px; padding: 2px; height: 32px; }
.segmented span { flex: 1; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; color: %(primary)s; border-radius: 7px; }
.segmented span.on { background: #fff; box-shadow: 0 3px 8px rgba(0,0,0,.12), 0 3px 1px rgba(0,0,0,.04); font-weight: 700; }
""" % T


def status_bar_phone():
    return f"""
<div class="island"></div>
<div class="statusbar" style="height:54px;padding:6px 34px 0 50px;font-size:17px;">
  <span style="width:60px;text-align:center">9:41</span>
  <span class="sb-right">
    {cellular_svg()}
    {icon('wifi', 18, '#000', 2.6)}
    <span class="battery"><span class="shell"><span class="level" style="display:block;width:21px;height:9px"></span></span><span class="nub"></span></span>
  </span>
</div>"""


def status_bar_ipad():
    return f"""
<div class="statusbar" style="height:24px;padding:0 22px 0 24px;font-size:14px;">
  <span>9:41 AM&nbsp;&nbsp;Wed Mar 10</span>
  <span class="sb-right">
    {icon('wifi', 15, '#000', 2.6)}
    <span style="font-size:13px">100%</span>
    <span class="battery"><span class="shell"><span class="level" style="display:block;width:19px;height:8px"></span></span><span class="nub"></span></span>
  </span>
</div>"""


def cellular_svg():
    bars = "".join(
        f'<rect x="{i * 4.6}" y="{10 - h}" width="3.2" height="{h}" rx="0.9" fill="#000"/>'
        for i, h in enumerate([3.6, 5.6, 7.8, 10])
    )
    return f'<svg class="ic" width="18" height="10" viewBox="0 0 18 10">{bars}</svg>'


def tab_bar_phone(selected):
    items = [("Today", "clock"), ("Insights", "chart-no-axes-column"), ("Profile", "circle-user-round")]
    tabs = "".join(
        f'<div class="tab{" on" if title == selected else ""}">{icon(name, 26, "currentColor", 2.0 if title == selected else 1.8)}<span>{title}</span></div>'
        for title, name in items
    )
    return f'<div class="tabbar">{tabs}</div><div class="home"></div>'


def tab_bar_ipad(selected):
    spans = "".join(
        f'<span class="{"on" if t == selected else ""}">{t}</span>' for t in ["Today", "Insights", "Profile"]
    )
    return f'<div class="ipad-tabs">{spans}</div>'


# ---------------------------------------------------------------- app pieces

def live_header():
    return f"""
<div class="row" style="gap:12px;min-height:44px">
  <div style="font-size:34px;font-weight:800;letter-spacing:-0.01em">Live Wage<span style="color:{T['green']}">.</span></div>
  <div class="spacer"></div>
  <div style="width:44px;height:44px;display:flex;align-items:center;justify-content:center">{icon('settings', 22, T['secondary'], 2.1)}</div>
</div>
<div class="divider" style="margin-top:8px"></div>"""


def timer_ring(size=300):
    line = 14
    r_track = size / 2 - line / 2
    r_fill = size / 2 - line
    tick_r = size / 2 - line - 14
    c = size / 2
    circ = 2 * math.pi * r_track
    lit = int(PROGRESS * 60)
    ticks = []
    for i in range(60):
        h = 10 if i % 5 == 0 else 6
        color = T["green"] if i < lit else T["ringTick"]
        opacity = 0.75 if i < lit else 1
        ticks.append(
            f'<rect x="{c - 1}" y="{c - tick_r - h / 2}" width="2" height="{h}" rx="1" fill="{color}" fill-opacity="{opacity}" '
            f'transform="rotate({i * 6} {c} {c})"/>'
        )
    return f"""
<div style="position:relative;width:{size}px;height:{size}px;margin:0 auto">
  <svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="position:absolute;inset:0;overflow:visible">
    <defs><filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter></defs>
    <circle cx="{c}" cy="{c}" r="{r_fill}" fill="{T['ringFill']}"/>
    <circle cx="{c}" cy="{c}" r="{r_track}" fill="none" stroke="{T['ringTrack']}" stroke-width="{line}"/>
    <circle cx="{c}" cy="{c}" r="{r_track}" fill="none" stroke="{T['green']}" stroke-opacity="0.45" stroke-width="{line}"
      stroke-linecap="round" stroke-dasharray="{circ * PROGRESS} {circ}" transform="rotate(-90 {c} {c})" filter="url(#glow)"/>
    <circle cx="{c}" cy="{c}" r="{r_track}" fill="none" stroke="{T['green']}" stroke-width="{line}"
      stroke-linecap="round" stroke-dasharray="{circ * PROGRESS} {circ}" transform="rotate(-90 {c} {c})"/>
    {''.join(ticks)}
  </svg>
  <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:0 40px">
    <div style="font-size:15px;font-weight:650;text-transform:uppercase;letter-spacing:1px;color:{T['muted']}">Working…</div>
    <div class="num" style="font-size:44px;font-weight:800;line-height:1">{clock(ELAPSED)}</div>
    <div class="row" style="gap:7px;min-height:44px;padding:0 14px;font-size:15px;font-weight:800;text-transform:uppercase;color:{T['greenText']}">
      {pause_filled(14, T['greenText'])}<span>Pause</span></div>
  </div>
</div>"""


def timer_column():
    per_minute = money(PER_SEC * 60)
    remaining = short_duration(DAY_SECONDS - ELAPSED)
    return f"""
<div style="padding-top:24px;display:flex;flex-direction:column;align-items:center;gap:10px">
  <div class="label-caps">Earning per second</div>
  <div class="num" style="font-size:72px;font-weight:800;line-height:1.02;color:{T['green']};letter-spacing:-0.01em">{per_second_text(PER_SEC)}</div>
  <div class="num" style="font-size:15px;font-weight:650;color:{T['greenText']};background:{T['greenSoft']};border-radius:999px;padding:0 16px;height:34px;display:flex;align-items:center">{per_minute} per minute</div>
</div>
<div style="padding:28px 0">{timer_ring()}</div>
<div class="divider"></div>
<div style="padding-top:20px;display:flex;flex-direction:column;align-items:center;gap:6px">
  <div class="label-caps">Earnings so far</div>
  <div class="num" style="font-size:44px;font-weight:800;line-height:1.05;color:{T['green']}">{money(EARNED)}</div>
  <div style="font-size:13px;font-weight:550;color:{T['muted']}">{remaining} left · {money(NET_DAILY)} by 5:00 PM</div>
</div>
<div class="btn" style="margin-top:20px;background:{T['stopBg']};color:{T['stopText']}">{stop_filled(15, T['stopText'])}<span>End day</span></div>"""


SPENDING = [("Netflix subscription", 15.49), ("Coffee run", 6.50), ("Weekly groceries", 82.0), ("Cheap flight", 249.0)]


def coverage_card():
    rows = []
    for title, amount in SPENDING:
        covered = EARNED >= amount
        if covered:
            lead = check_circle_filled(24, T["green"])
            tail = f'<span class="num" style="font-size:15px;font-weight:650;color:{T["muted"]}">{money(amount)}</span>'
        else:
            progress = min(EARNED / amount, 1)
            lead = f'<span style="width:24px;height:24px;border-radius:50%;border:2px dashed {T["subtle"]};flex:none"></span>'
            tail = (
                f'<div class="bar" style="width:48px;height:6px"><i style="width:{progress * 100:.1f}%;background:{T["primary"]}"></i></div>'
                f'<span class="num" style="font-size:15px;font-weight:650;color:{T["muted"]};margin-left:12px">{int(progress * 100)}% of {whole_money(amount)}</span>'
            )
        rows.append(
            f'<div class="row" style="gap:12px;min-height:36px">{lead}'
            f'<span style="font-size:15px;font-weight:750">{title}</span><span class="spacer"></span>{tail}</div>'
        )
    return f"""
<div class="card" style="padding:14px 18px;display:flex;flex-direction:column;gap:4px">
  <div style="font-size:15px;font-weight:750;color:{T['secondary']};padding-bottom:4px">Today's pay already covers</div>
  {''.join(rows)}
</div>"""


def breakdown_card():
    gross_day = GROSS / DAYS
    lines = [
        ("Take-home", NET, True),
        ("Federal income tax", EST["federalIncomeTax"], False),
        ("Social Security + Medicare", FICA, False),
        ("NY state income tax", EST["stateIncomeTax"], False),
        ("NYC resident tax", EST["localIncomeTax"], False),
    ]
    rows = "".join(
        f"""<div style="display:flex;flex-direction:column;gap:6px">
  <div class="row"><span style="font-size:15px;font-weight:650;color:{T['secondary']}">{title}</span><span class="spacer"></span>
  <span class="num" style="font-size:15px;font-weight:750">{money(amount / DAYS)}</span></div>
  <div class="bar" style="height:8px"><i style="width:{amount / GROSS * 100:.2f}%;background:{T['green'] if take else T['taxBar']}"></i></div>
</div>"""
        for title, amount, take in lines
    )
    rate = f"{TOTAL_TAX / GROSS * 100:.1f}%"
    return f"""
<div class="card" style="padding:20px;display:flex;flex-direction:column;gap:14px">
  <div style="font-size:20px;font-weight:800">Where your pay goes</div>
  <div class="segmented"><span>Hour</span><span class="on">Day</span><span>Year</span></div>
  <div style="font-size:15px;font-weight:650;color:{T['muted']}">{money(gross_day)} gross a workday · {rate} goes to tax</div>
  <div style="display:flex;flex-direction:column;gap:12px">{rows}</div>
</div>"""


def app_header(caption, title, badge=False):
    trailing = ""
    if badge:
        trailing = (
            f'<div style="width:44px;height:44px;border-radius:50%;background:{T["elevated"]};border:1px solid {T["stroke"]};'
            f'display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:800;color:{T["secondary"]}">AR</div>'
        )
    return f"""
<div class="row" style="align-items:flex-end;gap:12px">
  <div style="display:flex;flex-direction:column;gap:2px">
    <div style="font-size:15px;font-weight:650;color:{T['muted']}">{caption}</div>
    <div style="font-size:34px;font-weight:800;line-height:1.15;letter-spacing:-0.01em">{title}</div>
  </div>
  <div class="spacer"></div>{trailing}
</div>"""


def hero_card():
    d = money(NET_DAILY)
    major, minor = d[:-3], d[-3:]
    per_hour = PER_SEC * 3600
    tiles = "".join(
        f"""<div style="flex:1;background:{T['heroTile']};border-radius:16px;padding:10px 12px;display:flex;flex-direction:column;gap:2px">
  <span style="font-size:12px;font-weight:650;color:{T['heroSecondary']}">{t}</span>
  <span class="num" style="font-size:17px;font-weight:800;color:{T['heroText']}">{v}</span></div>"""
        for t, v in [("Per hour", friendly_rate(per_hour)), ("Per minute", friendly_rate(per_hour / 60)), ("Per second", friendly_rate(PER_SEC))]
    )
    return f"""
<div style="background:{T['hero']};border-radius:28px;padding:22px;display:flex;flex-direction:column;gap:16px">
  <div class="row" style="gap:8px;font-size:15px;font-weight:650;color:{T['heroSecondary']}">{icon('clock', 14, T['heroSecondary'], 2.6)}<span>8-hour day · usual start 9:00 AM</span></div>
  <div style="display:flex;flex-direction:column;gap:4px">
    <div style="font-size:15px;font-weight:650;color:{T['heroSecondary']}">You'll take home per workday</div>
    <div class="num" style="display:flex;align-items:baseline;line-height:1.05">
      <span style="font-size:56px;font-weight:800;color:{T['heroText']};letter-spacing:-0.01em">{major}</span>
      <span style="font-size:30px;font-weight:800;color:{T['heroSecondary']}">{minor}</span></div>
  </div>
  <div class="row" style="gap:8px">{tiles}</div>
  <div class="btn" style="background:{T['heroText']};color:#1F1812">{play_filled(15, '#1F1812')}<span>Start workday</span></div>
</div>"""


def detail_row(icon_name, title, value):
    return f"""<div class="row" style="gap:12px;min-height:52px">
  <span style="width:32px;height:32px;border-radius:10px;background:{T['elevated']};display:flex;align-items:center;justify-content:center">{icon(icon_name, 17, T['secondary'], 2.1)}</span>
  <span style="font-size:15px;font-weight:650;color:{T['muted']}">{title}</span><span class="spacer"></span>
  <span style="font-size:15px;font-weight:750">{value}</span></div>"""


def setup_card():
    return f"""
<div class="card" style="padding:4px 18px">
  <div class="row" style="min-height:44px"><span style="font-size:15px;font-weight:750;color:{T['secondary']}">Using your saved setup</span>
    <span class="spacer"></span><span style="font-size:15px;font-weight:750;color:{T['greenText']}">Edit</span></div>
  <div class="divider"></div>{detail_row('briefcase', 'Income stream', 'Main Income')}
  <div class="divider"></div>{detail_row('circle-dollar-sign', 'Pay', '$85,000 / yr')}
  <div class="divider"></div>{detail_row('map-pin', 'Tax location', 'New York City, NY')}
  <div class="divider"></div>{detail_row('calendar', 'Schedule', 'Mon–Fri')}
</div>"""


def streak_card():
    return f"""
<div class="card row" style="gap:12px;padding:12px 16px">
  <span style="width:36px;height:36px;border-radius:50%;background:{T['amberSoft']};display:flex;align-items:center;justify-content:center">{filled('flame', 17, T['amberText'])}</span>
  <div style="display:flex;flex-direction:column;gap:1px">
    <span style="font-size:15px;font-weight:750">{CURRENT_STREAK}-day streak</span>
    <span style="font-size:13px;font-weight:550;color:{T['muted']}">Clock in on your next workday to keep it going</span></div>
</div>"""


def footnote():
    return (
        f'<div style="font-size:13px;font-weight:550;color:{T["muted"]};padding:0 4px;line-height:1.35">'
        f'Estimates only, not tax advice. Based on bundled {TAX_YEAR} tax rules; your data stays on this device.</div>'
    )


def week_chart():
    days = [
        ("S", 0, False, False, False), ("M", MON, False, False, True), ("T", TUE, False, False, True),
        ("W", EARNED, True, True, True), ("T", 0, False, False, True), ("F", 0, False, False, True), ("S", 0, False, False, False),
    ]
    future = [False, False, False, False, True, True, True]
    peak = max(max(d[1] for d in days), NET_DAILY)
    cols = []
    for i, (sym, value, today, live, workday) in enumerate(days):
        expected = workday and value == 0 and (future[i] or today)
        label = ""
        if live:
            label = f'<span style="font-size:12px;font-weight:750;color:{T["greenText"]}">{whole_money(value)}</span>'
        elif expected:
            label = f'<span style="font-size:12px;font-weight:650;color:{T["muted"]}">est.</span>'
        if value > 0:
            h = max(value / peak * 140, 4)
            bar = f'<span style="width:26px;height:{h:.1f}px;border-radius:4px 4px 0 0;background:{T["green"]};opacity:{0.6 if live else 1}"></span>'
        elif expected:
            h = max(NET_DAILY / peak * 140, 4)
            bar = f'<span style="width:26px;height:{h:.1f}px;border-radius:4px 4px 0 0;border:1.5px dashed {T["subtle"]};border-bottom:none"></span>'
        else:
            bar = f'<span style="width:26px;height:2px;border-radius:2px;background:{T["progress"]}"></span>'
        sym_style = f'font-weight:{900 if today else 650};color:{T["primary"] if today else T["muted"]}'
        cols.append(
            f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:8px">'
            f'<div style="height:162px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px">{label}{bar}</div>'
            f'<span style="font-size:13px;{sym_style}">{sym}</span></div>'
        )
    return f'<div class="row" style="align-items:flex-end;gap:2px;padding-top:20px">{"".join(cols)}</div>'


def metric(title, value):
    return f"""<div style="flex:1;display:flex;flex-direction:column;gap:2px">
  <span style="font-size:12px;font-weight:650;color:{T['muted']}">{title}</span>
  <span class="num" style="font-size:17px;font-weight:800">{value}</span></div>"""


def weekly_card():
    return f"""
<div class="card" style="padding:20px">
  <div class="row" style="align-items:flex-start;gap:12px">
    <div style="display:flex;flex-direction:column;gap:2px">
      <span style="font-size:15px;font-weight:750;color:{T['secondary']}">Take-home this week</span>
      <span class="num" style="font-size:40px;font-weight:800;line-height:1.15">{money(WEEK_TOTAL)}</span>
      <span style="font-size:15px;font-weight:750;color:{T['greenText']}">+{money(EARNED)} so far today</span>
    </div>
    <div class="spacer"></div>
    <span style="width:44px;height:44px;border-radius:50%;background:{T['input']};border:1px solid {T['strong']};display:flex;align-items:center;justify-content:center">{icon('share', 18, T['primary'], 2.2)}</span>
  </div>
  {week_chart()}
  <div class="divider" style="margin:16px 0"></div>
  <div class="row" style="gap:8px">{metric('Days worked', '3')}{metric('Hours', f'{WEEK_HOURS:.1f}')}{metric('Avg day', money(WEEK_TOTAL / 3))}</div>
</div>"""


def savings_card():
    progress = SAVINGS_CURRENT / SAVINGS_TARGET
    remaining = SAVINGS_TARGET - SAVINGS_CURRENT
    workdays = math.ceil(remaining / NET_DAILY)
    return f"""
<div class="card" style="padding:20px;display:flex;flex-direction:column;gap:8px">
  <div class="row"><span style="font-size:15px;font-weight:750;color:{T['secondary']}">Savings target</span><span class="spacer"></span>
    <span style="font-size:15px;font-weight:750;color:{T['greenText']}">{round(progress * 100)}%</span></div>
  <div class="row" style="align-items:baseline;gap:6px"><span class="num" style="font-size:22px;font-weight:800">{whole_money(SAVINGS_CURRENT)}</span>
    <span style="font-size:15px;font-weight:650;color:{T['muted']}">of {whole_money(SAVINGS_TARGET)}</span></div>
  <div class="bar" style="height:10px;margin:4px 0"><i style="width:{progress * 100:.1f}%;background:{T['green']}"></i></div>
  <div style="font-size:13px;font-weight:550;color:{T['muted']}">{whole_money(remaining)} to go — about {workdays} workdays at your current pace</div>
</div>"""


def streak_tiles():
    def tile(title, value, glyph, tint):
        return f"""<div class="card" style="flex:1;padding:16px;display:flex;flex-direction:column;gap:6px">
  <div class="row" style="gap:6px;font-size:13px;font-weight:650;color:{T['muted']}">{filled(glyph, 15, tint)}<span>{title}</span></div>
  <div class="row" style="align-items:baseline;gap:4px"><span class="num" style="font-size:28px;font-weight:800">{value}</span>
    <span style="font-size:15px;font-weight:650;color:{T['muted']}">workdays</span></div></div>"""

    return f'<div class="row" style="gap:12px">{tile("Current streak", CURRENT_STREAK, "flame", T["amberText"])}{tile("Best streak", BEST_STREAK, "trophy", T["secondary"])}</div>'


ACHIEVEMENTS = [
    ("sun", "First $100 day", "Hit $100.00 take-home in a single tracked day.", True, 1, ""),
    ("banknote", "$1,000 week", "Bring home $1,000.00 across one tracked calendar week.", True, 1, ""),
    ("flame", "5-day streak", "Clock in for every scheduled workday five times in a row.", True, 1, ""),
    ("award", "30-day streak", "Hold a 30-workday streak on this income stream.", False, BEST_STREAK / 30, f"{BEST_STREAK}/30 days"),
]


def achievements_card():
    rows = []
    for i, (glyph, title, detail, done, progress, progress_text) in enumerate(ACHIEVEMENTS):
        if i:
            rows.append('<div class="divider"></div>')
        badge_bg = T["greenSoft"] if done else T["elevated"]
        badge_fg = T["greenText"] if done else T["muted"]
        glyph_svg = filled(glyph, 18, badge_fg) if glyph in ("sun", "flame") else icon(glyph, 18, badge_fg, 2.3)
        if done:
            status = f'<span class="row" style="gap:4px;font-size:13px;font-weight:750;color:{T["greenText"]}">{icon("check", 13, T["greenText"], 3)}Done</span>'
            bar = ""
        else:
            status = f'<span class="num" style="font-size:13px;font-weight:750;color:{T["muted"]}">{progress_text}</span>'
            bar = f'<div class="bar" style="height:6px;margin-top:2px"><i style="width:{progress * 100:.1f}%;background:{T["primary"]}"></i></div>'
        rows.append(f"""<div class="row" style="gap:12px;padding:12px 0">
  <span style="width:40px;height:40px;border-radius:12px;background:{badge_bg};display:flex;align-items:center;justify-content:center;flex:none">{glyph_svg}</span>
  <div style="flex:1;display:flex;flex-direction:column;gap:4px">
    <div class="row" style="gap:8px"><span style="font-size:15px;font-weight:750">{title}</span><span class="spacer"></span>{status}</div>
    <span style="font-size:13px;font-weight:550;color:{T['muted']};line-height:1.3">{detail}</span>{bar}
  </div></div>""")
    unlocked = sum(1 for a in ACHIEVEMENTS if a[3])
    return f"""
<div class="card" style="padding:16px 20px 8px">
  <div class="row" style="padding-bottom:6px"><span style="font-size:15px;font-weight:750;color:{T['secondary']}">Achievements</span><span class="spacer"></span>
    <span style="font-size:13px;font-weight:750;color:{T['muted']}">{unlocked} of {len(ACHIEVEMENTS)}</span></div>
  {''.join(rows)}
</div>"""


# ---------------------------------------------------------------- screens

def stack(*parts, gap=16):
    return f'<div style="display:flex;flex-direction:column;gap:{gap}px">{"".join(parts)}</div>'


def two_panes(left, right, right_pad=0):
    return (
        f'<div class="row" style="align-items:flex-start;gap:24px">'
        f'<div style="flex:1;min-width:0">{left}</div><div style="flex:1;min-width:0;padding-top:{right_pad}px">{right}</div></div>'
    )


def screen_live(wide):
    if wide:
        body = live_header() + two_panes(timer_column(), stack(breakdown_card(), coverage_card()), 24)
    else:
        body = live_header() + timer_column() + f'<div style="padding-top:28px">{stack(coverage_card(), breakdown_card())}</div>'
    return f'<div class="content" style="padding-top:4px">{body}</div>'


def screen_today(wide):
    header = app_header("Wednesday, Mar 10", "Today", badge=True)
    if wide:
        body = stack(header, two_panes(hero_card(), stack(setup_card(), streak_card(), footnote())))
    else:
        body = stack(header, hero_card(), setup_card(), streak_card(), footnote())
    return f'<div class="content" style="padding-top:8px">{body}</div>'


def screen_insights(wide):
    header = app_header("Mar 7 – 13, 2027", "Insights")
    if wide:
        body = stack(header, two_panes(weekly_card(), stack(savings_card(), streak_tiles(), achievements_card())))
    else:
        body = stack(header, weekly_card(), savings_card(), streak_tiles(), achievements_card())
    return f'<div class="content" style="padding-top:8px">{body}</div>'


SCREENS = {"live": screen_live, "today": screen_today, "insights": screen_insights}

IPHONE = [
    ("01-live-timer", "live", "top", "Watch your pay<br><em>grow by the second.</em>",
     "A live timer for your real take-home pay, after taxes."),
    ("02-today", "today", "top", "Know your <span style=\"white-space:nowrap\">take-home</span><br><em>before you clock in.</em>",
     "Per hour, per minute and per second, for your exact pay."),
    ("03-where-pay-goes", "live", "bottom", "See where<br><em>every dollar goes.</em>",
     "Federal, state and local tax for all 50 states, DC and NYC."),
    ("04-weekly-insights", "insights", "top", "Your week in<br><em style=\"white-space:nowrap\">take-home pay.</em>",
     "Daily totals, hours worked and a savings target that keeps pace."),
    ("05-streaks-badges", "insights", "bottom", "Build streaks.<br><em>Earn badges.</em>",
     "Clock in on each workday and watch the milestones add up."),
]

IPAD = [
    ("01-live-timer", "live", "Watch your pay <em>grow by the second.</em>",
     "A live timer for your real take-home pay, with every tax broken out."),
    ("02-weekly-insights", "insights", "Your week in <em>take-home pay.</em>",
     "Daily totals, a savings target, streaks and badges."),
    ("03-today", "today", "Know your take-home <em>before you clock in.</em>",
     "Per hour, per minute and per second, for your exact pay and location."),
]


def page(width, height, inner):
    css = CSS.replace("FONT_URL", FONT.as_uri()).replace("Wpx", f"{width}px").replace("Hpx", f"{height}px")
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{inner}</body></html>'


def iphone_page(screen, scroll, headline, sub):
    sw, sh, radius, bezel, scale, top = 440, 956, 55, 14, 0.72, 232
    dw, dh = sw + 2 * bezel, sh + 2 * bezel
    left = (440 - dw * scale) / 2
    app = SCREENS[screen](False)
    inner = f"""
<div class="caption" style="top:64px;padding:0 30px">
  <h1 style="font-size:35px">{headline}</h1>
  <p style="font-size:17px;margin-top:12px;max-width:340px">{sub}</p>
</div>
<div class="device" style="left:{left}px;top:{top}px;width:{dw}px;height:{dh}px;padding:{bezel}px;border-radius:{radius + bezel}px;transform:scale({scale});transform-origin:0 0">
  <div class="screen" style="width:{sw}px;height:{sh}px;border-radius:{radius}px">
    {status_bar_phone()}
    <div class="scroll" data-scroll="{scroll}" style="top:62px;bottom:83px">{app}</div>
    {tab_bar_phone('Insights' if screen == 'insights' else 'Today')}
  </div>
</div>"""
    return page(440, 956, inner)


def ipad_page(screen, headline, sub):
    sw, sh, radius, bezel, scale, top = 1376, 1032, 18, 22, 0.74, 168
    dw, dh = sw + 2 * bezel, sh + 2 * bezel
    left = (1376 - dw * scale) / 2
    app = SCREENS[screen](True)
    inner = f"""
<div class="caption" style="top:50px">
  <h1 style="font-size:46px">{headline}</h1>
  <p style="font-size:20px;margin-top:10px">{sub}</p>
</div>
<div class="device" style="left:{left}px;top:{top}px;width:{dw}px;height:{dh}px;padding:{bezel}px;border-radius:{radius + bezel}px;transform:scale({scale});transform-origin:0 0">
  <div class="screen" style="width:{sw}px;height:{sh}px;border-radius:{radius}px">
    {status_bar_ipad()}
    {tab_bar_ipad('Insights' if screen == 'insights' else 'Today')}
    <div class="scroll" data-scroll="top" style="top:84px;bottom:0">
      <div style="max-width:1100px;margin:0 auto">{app}</div>
    </div>
    <div class="home" style="width:300px;bottom:8px"></div>
  </div>
</div>"""
    return page(1376, 1032, inner)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, screen, scroll, headline, sub in IPHONE:
        path = OUT / f"iphone-{name}.html"
        path.write_text(iphone_page(screen, scroll, headline, sub))
        jobs.append({"html": str(path), "png": f"iphone-6.9/{name}.png", "w": 440, "h": 956, "scale": 3})
    for name, screen, headline, sub in IPAD:
        path = OUT / f"ipad-{name}.html"
        path.write_text(ipad_page(screen, headline, sub))
        jobs.append({"html": str(path), "png": f"ipad-13/{name}.png", "w": 1376, "h": 1032, "scale": 2})
    (OUT / "jobs.json").write_text(json.dumps(jobs, indent=2))
    print(f"net/day {money(NET_DAILY)}  per-second {per_second_text(PER_SEC)}  earned {money(EARNED)}  week {money(WEEK_TOTAL)}")
    print(f"wrote {len(jobs)} pages")


if __name__ == "__main__":
    main()
