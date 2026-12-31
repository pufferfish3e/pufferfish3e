#!/usr/bin/env python3
"""Render a rolling-year GitHub contribution calendar as themed Fugu WebPs with GIF fallbacks.

Fresh data comes directly from GitHub GraphQL. The verified historical fixture
contains levels and a total, not invented individual counts, and is only used
for offline CI and the initial PR preview.
"""
from __future__ import annotations

import argparse
import hashlib
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
from html.parser import HTMLParser
import re
import math
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from urllib.error import URLError
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
W, H = 846, 180
FPS, SWIM_MS, HOLD_MS = 60, 12000, 2000
SWIM_FRAMES = FPS * SWIM_MS // 1000
GIF_FRAMES = 50 * SWIM_MS // 1000
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
QUERY = """
query Calendar($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date weekday contributionCount contributionLevel }
        }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class Calendar:
    total: int
    start: date
    end: date
    levels: dict[date, int]

    def __post_init__(self):
        expected = {self.start + timedelta(days=i) for i in range((self.end - self.start).days + 1)}
        if not (365 <= len(expected) <= 366) or set(self.levels) != expected:
            raise ValueError("Missing, extra, or invalid contribution dates")
        if type(self.total) is not int or self.total < 0:
            raise ValueError("Invalid calendar total")
        if any(type(level) is not int or not 0 <= level <= 4 for level in self.levels.values()):
            raise ValueError("Invalid contribution level")


def from_github_response(payload: dict, start: date, end: date) -> Calendar:
    # GraphQL can return HTTP 200 with errors. Never replace the old calendar
    # on a partial, missing, or invalid response.
    if payload.get("errors"):
        raise ValueError("GitHub GraphQL reported an error")
    try:
        raw = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        total = raw["totalContributions"]
        levels: dict[date, int] = {}
        summed = 0
        for week in raw["weeks"]:
            for day in week["contributionDays"]:
                stamp = date.fromisoformat(day["date"])
                if start <= stamp <= end:
                    if stamp in levels:
                        raise ValueError("Duplicate contribution day")
                    count = day["contributionCount"]
                    if type(count) is not int or count < 0:
                        raise ValueError("Invalid contribution count")
                    level = LEVELS[day["contributionLevel"]]
                    if day["weekday"] != (stamp.weekday() + 1) % 7:
                        raise ValueError("GitHub weekday/date mismatch")
                    summed += count
                    levels[stamp] = level
    except (KeyError, TypeError) as exc:
        raise ValueError("Unexpected GitHub contribution calendar response") from exc
    if summed != total:
        raise ValueError("Daily counts do not add up to the reported calendar total")
    return Calendar(total, start, end, levels)


def fetch_calendar(login: str, token: str) -> Calendar:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    end = now.date()
    start = end - timedelta(days=365)
    variables = {"login": login, "from": start.isoformat() + "T00:00:00Z", "to": now.isoformat().replace("+00:00", "Z")}
    req = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/vnd.github+json", "User-Agent": "pufferfish3e-profile-calendar"},
        method="POST",
    )
    with urlopen(req, timeout=30) as response:
        payload = json.load(response)
    return from_github_response(payload, start, end)



class PublicCalendarParser(HTMLParser):
    """Read only contribution cells, their counts, and the public total."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = {}
        self.tooltips = {}
        self.heading = None
        self.current_key = None
        self.current_tag = None
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            key = attrs.get("id")
            if not key or key in self.cells:
                raise ValueError("Invalid public contribution cell")
            self.cells[key] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        elif tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-component-"):
            self.current_key = attrs["for"]
            self.current_tag = "tool-tip"
            self.buffer = []
        elif tag == "h2" and attrs.get("id") == "js-contribution-activity-description":
            self.current_key = None
            self.current_tag = "h2"
            self.buffer = []

    def handle_data(self, data):
        if self.current_tag:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag != self.current_tag:
            return
        value = " ".join(" ".join(self.buffer).split())
        if tag == "h2":
            self.heading = value
        else:
            if self.current_key in self.tooltips:
                raise ValueError("Duplicate public contribution tooltip")
            self.tooltips[self.current_key] = value
        self.current_tag = None
        self.current_key = None
        self.buffer = []


def from_public_html(html: str, start: date, end: date) -> Calendar:
    # The public endpoint returns the rolling-year calendar, sometimes with
    # leading days from a partial calendar week. Verify all displayed counts
    # against its own total before selecting the requested dates.
    parser = PublicCalendarParser()
    parser.feed(html)
    parser.close()
    heading = re.fullmatch(r"([\d,]+) contributions? in the last year", parser.heading or "")
    if not heading or not parser.cells or set(parser.cells) != set(parser.tooltips):
        raise ValueError("Public GitHub calendar format changed or is incomplete")
    displayed_total = int(heading[1].replace(",", ""))
    levels = {}
    total = 0
    seen = set()
    checked = 0
    for key, (stamp, level) in parser.cells.items():
        if stamp in seen:
            raise ValueError("Duplicate date in public GitHub calendar")
        seen.add(stamp)
        label = parser.tooltips[key]
        hit = re.match(r"^([\d,]+) contributions? on ", label)
        if hit:
            count = int(hit[1].replace(",", ""))
        elif label.startswith("No contributions on "):
            count = 0
        else:
            raise ValueError("Invalid public contribution count")
        checked += count
        if start <= stamp <= end:
            levels[stamp] = level
            total += count
    if checked != displayed_total:
        raise ValueError("Public GitHub contribution counts do not match total")
    return Calendar(total, start, end, levels)


def fetch_public_calendar(login: str) -> Calendar:
    """Unauthenticated fallback: fetch only the user's public profile calendar."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", login):
        raise ValueError("Invalid GitHub username")
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=365)
    req = Request(
        f"https://github.com/users/{login}/contributions",
        headers={"Accept": "text/html", "Accept-Language": "en-US,en;q=0.9", "User-Agent": "pufferfish3e-profile-calendar"},
    )
    with urlopen(req, timeout=30) as response:
        html = response.read(2_000_000).decode("utf-8")
    return from_public_html(html, start, end)


def read_fixture(path: Path) -> Calendar:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    return Calendar(data["total"], date.fromisoformat(data["start"]), date.fromisoformat(data["end"]), {date.fromisoformat(d): n for d, n in data["levels"].items()})


def font(size: int, bold: bool = False):
    # DejaVu, not SF Pro. Ubuntu installs this family by default.
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        # Keep refresh operational if a future runner image drops DejaVu.
        return ImageFont.load_default(size=size)


def rectangle(x, y, width, height):
    return tuple(round(p) for p in (x, y, x + width, y + height))


def day_position(day: date, sunday: date, columns: int):
    week = (day - sunday).days // 7
    weekday = (day.weekday() + 1) % 7
    step = 792 / columns
    return 43 + week * step, 65 + weekday * 13, min(11.6, step - 2.2)


def render(calendar: Calendar, output: Path, mascot_path: Path, dark: bool):
    theme = "dark" if dark else "light"
    page, base, fg, muted, border = ("#0d1117", "#171717", "#f5f5f5", "#a3a3a3", "#333333") if dark else ("#ffffff", "#ffffff", "#171717", "#737373", "#e5e5e5")
    palette = ["#26282b", "#214e4b", "#316b63", "#478d7b", "#77cbb0"] if dark else ["#eef0f3", "#d9ebe8", "#a4cbbd", "#62a294", "#236b61"]
    canvas = Image.new("RGBA", (W, H), page)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, W - 1, H - 1), radius=12, fill=base, outline=border)
    draw.text((16, 10), f"{calendar.total:,} contributions", font=font(22, True), fill=fg)
    draw.text((830, 15), "Fugu replay", font=font(12), fill=muted, anchor="rt")
    sunday = calendar.start - timedelta(days=(calendar.start.weekday() + 1) % 7)
    columns = (calendar.end - sunday).days // 7 + 1
    weeks: dict[int, list[tuple[float, int]]] = defaultdict(list)
    last_label = -999
    last_month = None
    for stamp, level in sorted(calendar.levels.items()):
        x, y, width = day_position(stamp, sunday, columns)
        draw.rounded_rectangle(rectangle(x, y, width, 10.8), radius=2, fill=palette[level])
        week = (stamp - sunday).days // 7
        weeks[week].append((y + 5, level))
        if stamp.month != last_month:
            # Avoid overlap when the first partial month is only a few days.
            if not (stamp == calendar.start and stamp.day > 20) and x - last_label >= 25:
                draw.text((x, 59), stamp.strftime("%b"), font=font(10), fill=muted, anchor="ls")
                last_label = x
            last_month = stamp.month
    for label, weekday in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        draw.text((16, 65 + weekday * 13 + 9), label, font=font(10), fill=muted, anchor="ls")
    draw.text((16, 169), f"{calendar.start.strftime('%d %b %Y')} – {calendar.end.strftime('%d %b %Y')} | GitHub contribution calendar", font=font(10), fill=muted, anchor="ls")

    path = [(30.0, 110.0)]
    last_y = 110.0
    for index in sorted(weeks):
        y = max(weeks[index], key=lambda pos: (pos[1], -abs(pos[0] - last_y)))[0]
        x = 43 + index * (792 / columns) + 5.8
        path.append((x, y))
        last_y = y
    path.append((829.0, last_y))

    atlas = Image.open(mascot_path).convert("RGBA")
    if atlas.width % atlas.height or atlas.width < atlas.height:
        raise ValueError("Invalid Fugu sprite atlas")
    sprites = [atlas.crop((i * atlas.height, 0, (i + 1) * atlas.height, atlas.height)).resize((68, 68), Image.Resampling.LANCZOS) for i in range(atlas.width // atlas.height)]

    def coord(t):
        x = path[0][0] + max(0, min(1, t)) * (path[-1][0] - path[0][0])
        index = next((i for i in range(1, len(path)) if path[i][0] >= x), len(path) - 1)
        a, b = path[index - 1], path[index]
        k = (x - a[0]) / max(1, b[0] - a[0])
        ease = (1 - math.cos(math.pi * k)) / 2
        return x, a[1] + (b[1] - a[1]) * ease + 1.5 * math.sin(t * math.pi * 18)

    if len(sprites) != 180:
        raise ValueError("Expected the complete 180-frame Blender swim atlas")

    frames = []
    for index in range(SWIM_FRAMES):
        t = index / (SWIM_FRAMES - 1)
        im = canvas.copy()
        x, y = coord(t)
        trails = [(j, *coord(t-delay)) for j, delay in enumerate((.014,.026,.04)) if t > delay]
        left = max(0, math.floor(min([x]+[b[1] for b in trails])-22))
        top = max(0, math.floor(min([y]+[b[2] for b in trails])-24))
        right = min(W, math.ceil(x+22))
        bottom = min(H, math.ceil(max([y]+[b[2] for b in trails])+24))
        layer = Image.new('RGBA', ((right-left)*2,(bottom-top)*2))
        bubble = ImageDraw.Draw(layer)
        def box(bx,by,bw,bh):
            return tuple(round(v*2) for v in (bx-left,by-top,bx+bw-left,by+bh-top))
        for j,bx,by in trails:
            r=2.7-j*.5
            bubble.ellipse(box(bx-r,by-r-6,r*2,r*2), fill=(255,190,106,130-j*30) if dark else (232,171,76,130-j*30))
        bubble.ellipse(box(x-11,y-9,22,20),fill=(244,177,74,55))
        layer=layer.filter(ImageFilter.GaussianBlur(1.2))
        sprite=sprites[index % len(sprites)]
        layer.alpha_composite(sprite,(round((x-left)*2-sprite.width/2),round((y-top)*2-sprite.height/2)))
        im.alpha_composite(layer.resize((right-left,bottom-top), Image.Resampling.LANCZOS),(left,top))
        frames.append(im.convert('RGB'))
    clear=canvas.convert('RGB')
    # Round timestamps, not individual durations: 16/17ms sums to exactly 12s.
    durations=[round((i+1)*1000/FPS)-round(i*1000/FPS) for i in range(SWIM_FRAMES)]
    webp=output/f'activity-{theme}.webp'
    frames[0].save(webp,save_all=True,append_images=frames[1:]+[clear],duration=durations+[HOLD_MS],loop=0,lossless=True,quality=80,method=2)
    sample=Image.new('RGB',(W,H*4))
    for j,k in enumerate((0,SWIM_FRAMES//4,SWIM_FRAMES//2,3*SWIM_FRAMES//4)):
        sample.paste(frames[k],(0,H*j))
    palette=sample.quantize(colors=256)
    gif_frames=[frames[round(i*FPS/50)].quantize(palette=palette,dither=Image.Dither.NONE) for i in range(GIF_FRAMES)]
    gif_frames.append(clear.quantize(palette=palette,dither=Image.Dither.NONE))
    gif=output/f'activity-{theme}.gif'
    gif_frames[0].save(gif,save_all=True,append_images=gif_frames[1:],duration=[20]*GIF_FRAMES+[HOLD_MS],loop=0,disposal=1,optimize=True)
    return [webp,gif]


def validate_animation(dest: Path):
    webp=dest.suffix=='.webp'
    motion_count=SWIM_FRAMES if webp else GIF_FRAMES
    with Image.open(dest) as im:
        if im.size!=(W,H) or im.n_frames!=motion_count+1 or im.info.get('loop')!=0:
            raise ValueError(f'Invalid animation geometry or frame count: {dest.name}')
        durations=[]; hashes=set()
        for i in range(im.n_frames):
            im.seek(i); im.load(); durations.append(im.info['duration'])
            if i<motion_count and webp:
                hashes.add(hashlib.sha256(im.tobytes()).digest())
        if sum(durations[:-1])!=SWIM_MS or durations[-1]!=HOLD_MS:
            raise ValueError(f'Invalid animation timing: {dest.name}')
        if webp and (set(durations[:-1])!={16,17} or len(hashes)!=motion_count):
            raise ValueError(f'Not {FPS} distinct frames/second: {dest.name}')
        if not webp and set(durations[:-1])!={20}:
            raise ValueError(f'Invalid GIF fallback timing: {dest.name}')
        print(f'{dest.name}: {motion_count} motion frames / {sum(durations[:-1])}ms, {durations[-1]}ms hold; {dest.stat().st_size:,} bytes')


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--login", help="Fetch this GitHub user's rolling-year calendar (GraphQL or public profile fallback)")
    mode.add_argument("--fixture", type=Path, help="Render the verified offline calendar fixture")
    parser.add_argument("--output", type=Path, default=ROOT / "assets/profile-v2")
    parser.add_argument("--mascot", type=Path, default=ROOT / "assets/profile-v2/activity-mascot.png")
    args = parser.parse_args()

    if args.fixture:
        calendar = read_fixture(args.fixture)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            try:
                calendar = fetch_calendar(args.login, token)
            except (URLError, OSError, ValueError) as exc:
                # Installation permission or transient API error: use only
                # the unauthenticated public-profile representation.
                print(f"GraphQL calendar unavailable ({type(exc).__name__}); trying public profile")
                calendar = fetch_public_calendar(args.login)
        else:
            calendar = fetch_public_calendar(args.login)
    # Build and validate all four files before replacing previous assets.
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output) as staged:
        staged = Path(staged)
        outputs = [dest for dark in (False,True) for dest in render(calendar,staged,args.mascot,dark)]
        for dest in outputs:
            validate_animation(dest)
        for dest in outputs:
            dest.replace(args.output / dest.name)
    print(f"Rendered {len(calendar.levels)} verified days, {calendar.total:,} contributions; {calendar.start} to {calendar.end}")


if __name__ == "__main__":
    main()
