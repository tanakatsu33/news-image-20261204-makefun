"""A hand-typeset, offline world newspaper. Original implementation for entry-14."""
from pathlib import Path
from functools import lru_cache
from math import ceil
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAPER = '#f6f2e9'
INK = '#172c35'
ACCENT = '#b6412d'
MUTED = '#53616a'
RULE = '#c9c6bb'
PALE = '#e6e5df'
FONTDIR = Path('/usr/share/fonts/truetype/dejavu')
canvas = Image.new('RGB', (1024, 1024), PAPER)
pen = ImageDraw.Draw(canvas)
warnings = []


def warn(message):
    warnings.append(message)
    print('WARNING:', message)


@lru_cache(None)
def font(size, face='regular'):
    filename = {'regular': 'DejaVuSans.ttf', 'bold': 'DejaVuSans-Bold.ttf',
                'serif': 'DejaVuSerif-Bold.ttf'}[face]
    return ImageFont.truetype(str(FONTDIR / filename), size)


def lines_for(text, f, width):
    lines = []
    for paragraph in text.split('\n'):
        line = ''
        for word in paragraph.split():
            candidate = (line + ' ' + word).strip()
            if pen.textlength(candidate, font=f) <= width:
                line = candidate
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
    return lines


def text_box(text, box, size=12, face='regular', color=INK, align='left', minimum=None):
    """Measure before painting; a local tile is a final hard containment boundary."""
    x, y, w, h = map(int, box)
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > 1024 or y + h > 1024:
        warn(f'Text box outside page: {box}: {text!r}')
        return False
    minimum = size if minimum is None else minimum
    chosen = None
    for pt in range(size, minimum - 1, -1):
        f = font(pt, face)
        lines = lines_for(text, f, w)
        step = pt + 3
        tallest = max((f.getbbox(line, anchor='lt')[3] for line in lines), default=0)
        height = max(0, len(lines) - 1) * step + tallest
        if height <= h and all(pen.textlength(line, font=f) <= w for line in lines):
            chosen = (f, lines, step)
            break
    if chosen is None:
        warn(f'Overflow in {box}: {text!r}')
        return False
    f, lines, step = chosen
    # Compare against the font's missing-character mask, including unsupported Unicode.
    tofu = f.getmask('\U0010ffff')
    missing = (tofu.size, bytes(tofu))
    for ch in set(text) - set(' \n'):
        mask = f.getmask(ch)
        if (mask.size, bytes(mask)) == missing:
            warn(f'Missing glyph {ch!r} in {text!r}')
    tile = Image.new('RGBA', (w, h))
    local = ImageDraw.Draw(tile)
    for row, line in enumerate(lines):
        tw = local.textlength(line, font=f)
        tx = (w - tw) / 2 if align == 'center' else 0
        bounds = local.textbbox((tx, row * step), line, font=f, anchor='lt')
        if bounds[0] < -1 or bounds[2] > w or bounds[3] > h:
            warn(f'Glyph bounds {bounds} exceed {box}: {line!r}')
        local.text((tx, row * step), line, font=f, fill=color, anchor='lt')
    canvas.paste(tile, (x, y), tile)
    return True


def rule(y, x=20, end=1004, color=RULE, width=1):
    pen.line((x, y, end, y), fill=color, width=width)


def chip(label, x, y, size=8):
    f = font(size, 'bold')
    width = ceil(pen.textlength(label, font=f)) + 10
    height = size + 7
    if x < 0 or y < 0 or x + width > 1024 or y + height > 1024:
        warn(f'Badge outside page: {label} at {(x, y)}')
    fill = ACCENT if label == 'CONFIRMED' else PAPER if label == 'OFFICIAL' else PALE
    edge = ACCENT if label != 'REPORTED' else RULE
    pen.rounded_rectangle((x, y, x + width, y + height), radius=2, fill=fill, outline=edge)
    text_box(label, (x + 5, y + 3, width - 10, height - 4), size, 'bold',
             '#ffffff' if label == 'CONFIRMED' else INK)
    return width


# Each feature is one distinct story. Map pins use these same story numbers.
FEATURES = [
    (2, 'EUROPE · DIPLOMACY', 'UK & France reject\nRussia’s call claim',
     'Joint protest over envoy summons.', 'BBC', 'OFFICIAL', (2, 49)),
    (3, 'MIDDLE EAST · WAR & PEACE', 'Iran urges dialogue\nat Tehran summit',
     'ECO bloc meets; Pakistan offers talks.', 'Al Jazeera', 'OFFICIAL', (51, 35)),
    (4, 'NORTH AFRICA · MIGRATION', '23 die in shipwreck\noff Tunisia',
     'Four children dead; at least 14 rescued.', 'Al Jazeera', 'OFFICIAL', (11, 35)),
    (5, 'SOUTH ASIA · ECONOMY', 'India lifts repo\nrate to 6%',
     '50-basis-point rise; committee votes 5–1.', 'The Hindu', 'OFFICIAL', (78, 22)),
    (6, 'NORTH AMERICA · TECHNOLOGY', 'TSMC adds $100bn\nto Arizona plans',
     'Total planned investment hits $365bn.', 'AJ / TechCrunch', 'CONFIRMED', (-112, 33)),
    (7, 'CENTRAL ASIA · POLITICS', 'President’s daughter\ntakes party helm',
     'Uzbekistan: Saida Mirziyoyeva elected.', 'Al Jazeera', 'OFFICIAL', (64, 42)),
    (8, 'OCEANIA · CONSUMER LAW', 'Woolworths loses\nfake-discount case',
     'Australian court finds shoppers misled.', 'BBC', 'REPORTED', (134, -25)),
    (9, 'GLOBAL HEALTH · UNITED STATES', '29.8m Americans\nlack insurance',
     'Friday CDC release puts share at 8.8%.', 'Al Jazeera / CDC', 'OFFICIAL', (-77, 39)),
]

# Brief wording is deliberately compact, not machine-truncated.
BRIEFS = [
    (10, 'US payrolls −6,000; jobless rate 4%', 'BBC', 'OFFICIAL'),
    (11, 'Bolton gets 6-month prison sentence', 'BBC/AJ', 'CONFIRMED'),
    (12, 'Cuba protests Havana leaflet flight', 'BBC/AJ', 'CONFIRMED'),
    (13, 'Colombia: 3 held over media bombs', 'AJ', 'OFFICIAL'),
    (14, 'Tuam update: 21 more infant remains', 'BBC', 'OFFICIAL'),
    (15, 'UBS counts 3,302 billionaires', 'BBC', 'OFFICIAL'),
    (16, '5 US exchanges plan 23/5 trading', 'BBC', 'REPORTED'),
    (17, 'Holiday pardon announced Friday', 'BBC', 'OFFICIAL'),
    (18, 'WEF offers chair to Lagarde', 'AJ', 'OFFICIAL'),
    (19, 'Canada announces Modi Dec 11–12 trip', 'TH', 'OFFICIAL'),
    (20, 'SpiceJet plans Dec 5–10 flight pause', 'TH', 'OFFICIAL'),
    (21, 'Ladakh council turnout: 71.85%', 'TH', 'OFFICIAL'),
    (22, 'Chess: draw; Sindarov leads 5.5–3.5', 'TH', 'REPORTED'),
    (23, 'Aikman to leave ESPN after Super Bowl', 'Y!/BBG', 'REPORTED'),
    (24, 'Ohio State withdraws from bowl bids', 'NYT', 'REPORTED'),
    (25, 'The Odyssey: 19 Critics Choice nods', 'Deadline', 'REPORTED'),
    (26, 'AP critics publish best films of 2026', 'AP', 'REPORTED'),
    (27, 'Optical “time reflection” observed', 'Phys.org', 'REPORTED'),
    (28, 'Perijove COVID variant spreads in US', 'Hill', 'REPORTED'),
    (29, 'Study: glucosamine–Alzheimer’s link', 'SciDaily', 'REPORTED'),
    (30, 'Hamilton urges Gaza flood relief', 'AJ', 'REPORTED'),
    (31, 'Groups report Omeir’s custody death', 'AJ', 'REPORTED'),
    (32, 'Spoof Ray-Ban shop protests Meta', 'AJ', 'REPORTED'),
    (33, 'Trump defends Nvidia chief Huang', 'BBC', 'REPORTED'),
    (34, 'Supreme Court denies Hasan appeal', 'AJ/TH', 'CONFIRMED'),
    (35, 'Falcon 9 launches from Florida', 'WESH', 'REPORTED'),
]


def masthead():
    rule(13, color=INK, width=3)
    text_box('THE WORLD IN ONE PICTURE', (20, 23, 984, 28), 26, 'serif', align='center')
    text_box('FRIDAY 4 DECEMBER 2026', (20, 61, 984, 55), 56, 'bold', align='center')
    text_box('35 STORIES · 8 REGIONS · EVERY STORY SOURCED AND BADGED',
             (20, 123, 984, 16), 13, 'bold', align='center')
    rule(145, color=INK, width=2)


def lead():
    pen.rectangle((20, 154, 1004, 249), fill=INK)
    text_box('01 / LEAD · MARKETS & THE AI ECONOMY', (33, 164, 650, 14), 11, 'bold', '#f2ba8b')
    text_box('AI fears shake world markets', (33, 186, 690, 35), 33, 'serif', '#ffffff')
    text_box('Nasdaq −2.4%; S&P 500 about −1.5%. Nvidia closes nearly 8% lower.',
             (33, 228, 740, 15), 12, color='#ffffff')
    text_box('BBC —', (843, 169, 145, 15), 11, color='#ffffff')
    chip('REPORTED', 889, 166, 9)
    text_box('TECH SELL-OFF', (813, 200, 176, 15), 12, 'bold', '#f2ba8b', 'center')
    text_box('ASIA → EUROPE → US', (797, 225, 191, 14), 10, color='#ffffff', align='center')


def numbers():
    text_box('THE DAY IN NUMBERS', (20, 261, 984, 15), 12, 'bold', ACCENT)
    facts = [('−2.4%', 'Nasdaq close · 01'), ('6%', 'India repo · 05'),
             ('$100bn', 'TSMC addition · 06'), ('23', 'Tunisia deaths · 04'),
             ('29.8m', 'US uninsured · 09'), ('3,302', 'Billionaires · 15'),
             ('71.85%', 'Ladakh vote · 21'), ('19', 'Odyssey nods · 25')]
    for i, (value, caption) in enumerate(facts):
        x = 20 + i * 123
        if i:
            pen.line((x - 6, 282, x - 6, 315), fill=RULE)
        text_box(value, (x, 281, 115, 24), 23, 'bold')
        text_box(caption, (x, 307, 117, 12), 9, color=MUTED)
    rule(326)


def feature_grid():
    for i, (num, region, headline, summary, source, badge, _) in enumerate(FEATURES):
        x = 20 + (i % 4) * 248
        y = 336 + (i // 4) * 130
        pen.rectangle((x, y, x + 239, y + 120), outline=RULE, fill='#fcfaf5')
        pen.rectangle((x, y, x + 28, y + 20), fill=ACCENT)
        text_box(f'{num:02}', (x + 5, y + 4, 23, 14), 12, 'bold', '#ffffff')
        text_box(region, (x + 35, y + 6, 198, 12), 9, 'bold', MUTED)
        text_box(headline, (x + 9, y + 29, 222, 49), 19, 'bold', minimum=18)
        text_box(summary, (x + 9, y + 84, 222, 13), 10, minimum=9)
        text_box(source + ' —', (x + 9, y + 104, 135, 12), 9, color=MUTED)
        chip(badge, x + 159, y + 101, 8)


def world_map():
    # Original coarse coast silhouettes, intentionally diagrammatic, not territorial borders.
    x, y, w, h = 26, 638, 345, 94
    def project(lon, lat):
        return (x + (lon + 180) / 360 * w, y + (80 - lat) / 140 * h)
    for lat in (-30, 0, 30, 60):
        pen.line((project(-180, lat), project(180, lat)), fill='#d9dfdc')
    for lon in (-120, -60, 0, 60, 120):
        pen.line((project(lon, -60), project(lon, 80)), fill='#d9dfdc')
    continents = [
        [(-168, 70), (-130, 72), (-110, 60), (-60, 53), (-80, 25), (-99, 15), (-117, 31), (-140, 58)],
        [(-80, 12), (-49, -2), (-35, -9), (-58, -55), (-74, -39)],
        [(-52, 60), (-25, 70), (-32, 81), (-57, 79)],
        [(-10, 36), (-18, 16), (-5, 4), (12, -5), (20, -35), (35, -25), (51, 10), (34, 30)],
        [(-10, 37), (-10, 59), (30, 71), (70, 75), (140, 64), (177, 53), (140, 35), (118, 20),
         (105, -5), (76, 8), (66, 25), (40, 30), (25, 42)],
        [(113, -22), (135, -11), (154, -28), (146, -40), (115, -34)],
        [(47, -13), (50, -17), (47, -26), (44, -24)],
        [(172, -35), (178, -40), (168, -47), (165, -44)],
    ]
    for shape in continents:
        pen.polygon([project(*p) for p in shape], fill='#b9c7c3', outline='#94a7a3')
    offsets = {2: (-8, -11), 3: (-5, 8), 4: (-8, 8), 5: (4, 5), 6: (0, 0),
               7: (6, -10), 8: (0, 0), 9: (0, 0)}
    for number, *_, coords in FEATURES:
        px, py = project(*coords)
        ox, oy = offsets[number]
        pen.line((px, py, px + ox, py + oy), fill=INK, width=1)
        pen.ellipse((px - 1, py - 1, px + 1, py + 1), fill=INK)
        px, py = px + ox, py + oy
        pen.ellipse((px - 8, py - 8, px + 8, py + 8), fill=ACCENT, outline=PAPER)
        text_box(str(number), (int(px - 6), int(py - 5), 12, 12), 10, 'bold', '#ffffff', 'center')


def context_band():
    pen.rectangle((20, 602, 1004, 747), fill='#e9ede7')
    text_box('WHERE THE NEWS HAPPENED', (29, 613, 340, 16), 12, 'bold')
    world_map()
    text_box('Pins 02–09 match featured panels · schematic', (29, 735, 340, 11), 9, color=MUTED)
    pen.line((380, 612, 380, 738), fill=RULE)
    text_box('THE DAY IN UTC', (394, 613, 280, 17), 13, 'bold')
    text_box('Publication times · not event times', (394, 634, 285, 12), 9, color=MUTED)
    rows = [('05:16', 'India rate decision · TH'), ('14:59', 'US jobs report · BBC'),
            ('18:34', 'UK–France joint protest · BBC'), ('21:02', 'TSMC expansion · AJ'),
            ('23:02', 'Tunisia shipwreck · AJ')]
    for i, (hour, detail) in enumerate(rows):
        yy = 653 + i * 17
        text_box(hour, (394, yy, 46, 13), 10, 'bold', ACCENT)
        text_box(detail, (444, yy, 245, 13), 10)
    pen.line((697, 612, 697, 738), fill=RULE)
    text_box('DATE CHECK / LEFT OUT', (711, 613, 282, 17), 12, 'bold', ACCENT)
    text_box('Sarov blast: Thu 3 Dec, not Friday.\nHuang Senate hearing: Thu 3 Dec.\nZellige UNESCO decision: Thu 3 Dec.\nNVS-03 activation: Thu 3 Dec.\nHAL maiden flight: 19 November.',
             (711, 637, 282, 87), 10, color=INK)
    text_box('Holiday: Friday announcement, not signing.', (711, 730, 282, 12), 9, color=MUTED)


def briefs():
    text_box('MORE OF THE DAY', (20, 761, 400, 19), 17, 'serif')
    text_box('10–35 / FRIDAY EVENTS & FIRST REPORTS', (544, 766, 460, 14), 11, 'bold', MUTED, 'center')
    rule(786, color=INK)
    for i, (number, title, source, badge) in enumerate(BRIEFS):
        column, row = divmod(i, 9)
        x = 20 + column * 332
        y = 796 + row * 19
        text_box(f'{number:02}', (x, y, 21, 14), 10, 'bold', ACCENT)
        text_box(title, (x + 23, y, 215, 14), 11, minimum=9)
        text_box(source, (x + 241, y + 1, 32, 11), 7, 'bold', MUTED, minimum=6)
        chip(badge, x + 275, y - 2, 6)
        rule(y + 15, x, x + 320)
    for x in (345, 677):
        pen.line((x, 796, x, 963), fill=RULE)
    text_box('29: association, not proof of causation.',
             (707, 950, 291, 12), 9, color=MUTED)


def footer():
    rule(974, color=INK, width=2)
    text_box('SOURCES: BBC · Al Jazeera (AJ) · The Hindu (TH) · AP · Deadline · Phys.org · The Hill · ScienceDaily · WESH · NYT · Yahoo/Bloomberg',
             (20, 983, 984, 12), 9, color=MUTED, align='center')
    text_box('CONFIRMED = corroborated outlets   |   OFFICIAL = attributed institution, not independent proof   |   REPORTED = publisher report',
             (20, 1001, 984, 12), 9, color=INK, align='center')


def main():
    story_numbers = [1] + [item[0] for item in FEATURES] + [item[0] for item in BRIEFS]
    assert sorted(story_numbers) == list(range(1, 36)), 'Story missing or duplicated'
    masthead()
    lead()
    numbers()
    feature_grid()
    context_band()
    briefs()
    footer()
    if warnings:
        raise RuntimeError(f'{len(warnings)} layout/glyph warnings; fix before saving')
    destination = ROOT / 'entry.png'
    canvas.save(destination, format='PNG', optimize=True)
    size = destination.stat().st_size
    assert canvas.size == (1024, 1024) and size <= 1048576
    print(f'entry.png: 1024x1024; {size} bytes; {len(warnings)} warnings')


if __name__ == '__main__':
    main()
