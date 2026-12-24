"""Render the ten-second short and sample the encoded video."""

import io
import math
from pathlib import Path
import random
import subprocess as sp
import tempfile
import wave

import cairocffi as cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RATE = 1080, 1920, 30, 48000
BEAT = 7 * FPS
BG, INK, RED = (9, 19, 29), (246, 238, 215), (255, 57, 49)
OUT = Path("output")


def ease(t, start, end):
    x = min(1, max(0, (t - start) / (end - start)))
    return x * x * (3 - 2 * x)


def color(ctx, rgb, alpha=1):
    ctx.set_source_rgba(*(v / 255 for v in rgb), alpha)


def line(c, pts, width=1.5, opacity=0.7, fill=False):
    c.move_to(*pts[0])
    for p in pts[1:]:
        if len(p) == 6:
            c.curve_to(*p)
        else:
            c.line_to(*p)
    if fill:
        c.close_path()
        color(c, BG)
        c.fill_preserve()
    color(c, INK, opacity)
    c.set_line_width(width)
    c.stroke()


def circle(c, x, y, r, rgb=INK, a=1, width=0):
    c.arc(x, y, r, 0, 2 * math.pi)
    color(c, rgb, a)
    if width:
        c.set_line_width(width)
        c.stroke()
    else:
        c.fill()


def airframe(c):
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for side in (-1, 1):
        c.save()
        c.scale(side, 1)
        line(
            c,
            [
                (0, -196),
                (586, -125),
                (681, -111, 719, -55, 680, -8),
                (645, 25, 425, 72, 143, 110),
                (88, 120, 86, 155, 50, 195),
                (0, 195),
            ],
            3,
            1,
            True,
        )
        line(c, [(76, -160), (598, -98), (649, -90, 668, -71, 675, -48)])
        line(
            c, [(76, 52), (364, 6), (661, -38), (677, -38, 682, -26, 680, -8)], 2, 0.95
        )
        line(c, [(76, 44), (365, -2), (659, -46)], 1, 0.55)
        for i in range(7):
            x = 138 + i * 74
            top = -196 + x * 0.121
            bottom = 52 - (x - 76) * 0.152
            line(c, [(x, top), (x, bottom)], 1, 0.58)
            c.set_dash([1.8, 6])
            line(c, [(x + 5, top + 3), (x + 5, bottom)], 1.5, 0.58)
            c.set_dash([])
            if i in (0, 3, 6):
                line(c, [(x, bottom), (x, 110 - (x - 138) * 0.19)], 1.8)
            if i in (1, 4):
                circle(c, x + 37, top + 60, 13, INK, 0.72, 1.6)
                circle(c, x + 37, top + 60, 9, INK, 0.5, 1)
        for x in (166, 186, 258):
            y = -196 + x * 0.121
            line(
                c, [(x, y), (x, y - 17), (x + 6, y - 17), (x + 6, y + 1)], 1.8, 1, True
            )
        line(
            c,
            [(12, 320), (240, 420), (279, 440, 278, 481, 240, 481), (10, 490)],
            3,
            1,
            True,
        )
        line(c, [(22, 431), (264, 450)])
        for x in range(68, 231, 40):
            line(c, [(x, 323 + x * 0.44), (x, 431 + x * 0.073)], 1, 0.5)
        line(
            c,
            [
                (0, -490),
                (252, -477),
                (292, -478, 308, -453, 262, -454),
                (46, -465),
                (0, -475),
            ],
            2,
            0.86,
            True,
        )
        c.restore()
    body = [
        (0, -553),
        (53, -539, 67, -475, 70, -392),
        (79, -236, 92, -80, 69, 76),
        (54, 189, 37, 322, 25, 434),
        (20, 486, 14, 531, 0, 539),
    ]
    line(
        c,
        body
        + [
            (-14, 531, -20, 486, -25, 434),
            (-37, 322, -54, 189, -69, 76),
            (-92, -80, -79, -236, -70, -392),
            (-67, -475, -53, -539, 0, -553),
        ],
        3,
        1,
        True,
    )
    for y, x in [
        (-491, 53),
        (-476, 59),
        (-449, 64),
        (-273, 76),
        (-260, 77),
        (-219, 79),
        (40, 74),
        (119, 63),
        (221, 49),
        (318, 37),
        (389, 29),
    ]:
        line(c, [(-x, y), (0, y - 9, x, y, x, y)], 1.6, 0.82)
    for side in (-1, 1):
        c.save()
        c.scale(side, 1)
        line(
            c,
            [(0, -218), (74, -210, 72, -85, 50, -24), (34, 15, 14, 24, 0, 25)],
            2.4,
            1,
        )
        line(
            c,
            [(0, -181), (24, -180, 42, -174, 56, -165), (51, -50), (0, -31)],
            1.8,
            0.85,
        )
        line(c, [(40, -428), (56, -425), (59, -291), (47, -289)], 1, 0.68)
        for y in range(-420, -300, 15):
            line(c, [(48, y), (55, y + 4)], 3, 0.85)
        line(c, [(52, 45), (17, 365)], 1, 0.6)
        line(c, [(0, 303), (15, 392, 10, 540, 0, 558)], 2.5, 1)
        c.restore()


def damage():
    rng = random.Random(85)
    dots = []
    for side, count in [(1, 88), (-1, 58)]:
        for _ in range(count):
            for trial in range(100):
                x = rng.uniform(104, 585)
                if trial < 8 and side == 1:
                    x = rng.gauss(285, 90)
                    if not 105 < x < 480:
                        continue
                y = rng.uniform(-178 + x * 0.121, 117 - x * 0.24)
                if all(math.hypot(side * x - u, y - v) > 21 for u, v in dots):
                    dots.append((side * x, y))
                    break
        for _ in range(13):
            x = rng.uniform(51, 225)
            dots.append((side * x, rng.uniform(336 + 0.44 * x, 470)))
    for y in range(56, 370, 14):
        x = rng.uniform(-1, 1) * (65 - 0.13 * y)
        dots.append((x, y))
    rng.shuffle(dots)
    return [(x, y, rng.uniform(5, 9)) for x, y in dots]


DOTS = damage()


def illustration(n):
    t = n / FPS
    zoom = ease(t, 0.85, 3.92)
    back = ease(t, 4.06, 6.8)
    fade = ease(t, 7.45, 9.22)
    hit = math.exp(-10 * (t - 7)) if n >= BEAT else 0
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surface)
    color(c, BG)
    c.paint()
    color(c, INK, 0.065 * hit)
    c.paint()
    c.push_group()
    c.save()
    c.translate(540, 760)
    c.scale(*[1.19 + 0.035 * t + 1.7 * zoom - 1.34 * back + 0.09 * hit] * 2)
    c.rotate(-0.34 + 0.15 * zoom - 0.42 * back)
    c.translate(-283 * (zoom - back), 60 * (zoom - back) + back * (217 + 28 * fade))
    c.push_group()
    c.set_dash([12, 6, 2, 6])
    line(c, [(0, -800), (0, 870)], 1, 0.32)
    c.set_dash([])
    airframe(c)
    c.pop_group_to_source()
    dim = 0.81 * ease(t, 4, 5.6) if n < BEAT else 0.32 * ease(t, 7, 7.5)
    c.paint_with_alpha((1 - dim) * (1 - fade))
    for i, (x, y, r) in enumerate(DOTS):
        on = 1.05 + 2.7 * i / len(DOTS)
        a = (1 - 0.64 * ease(t, 1, 1.4) + 0.64 * ease(t, on, on + 0.08)) * (
            1 - ease(t, 4 + 0.006 * i, 4.58 + 0.006 * i)
        )
        if a > 0:
            pulse = math.exp(-7 * (t - on)) if t >= on else 0
            circle(c, x, y, r * (1.35 + pulse), RED, 0.16 * a)
            circle(c, x, y, r * (1 + 0.45 * pulse), RED, a)
    if n >= BEAT:
        for y, r in [(-363, 102), (-102, 114)]:
            circle(c, 0, y, r + 5 * hit, RED, 1, 4 + 4 * hit)
    c.restore()
    c.pop_group_to_source()
    mask = cairo.LinearGradient(0, 1300, 0, 1500)
    mask.add_color_stop_rgba(0, 0, 0, 0, 1)
    mask.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.mask(mask)
    return Image.frombytes("RGB", (W, H), bytes(surface.get_data()), "raw", "BGRX")


def font(size):
    path, index = sp.check_output(
        ["fc-match", "-f", "%{file}|%{index}", "Noto Sans CJK SC:style=Bold"], text=True
    ).split("|")
    f = ImageFont.truetype(path, size, index=int(index))
    if f.getname()[0] != "Noto Sans CJK SC":
        raise RuntimeError("Install fonts-noto-cjk first")
    return f


TITLE, SMALL = font(86), font(32)
GRAIN = Image.fromarray(
    np.random.default_rng(20).integers(0, 81, (H, W), dtype=np.uint8)
).convert("RGB")


def frame(n):
    image = illustration(n)
    draw = ImageDraw.Draw(image)
    if n < 30:
        lines = ["活着回来的飞机，", "弹孔都在这里。"]
    elif n < 120:
        lines = ["所以，该加固", "弹孔最多的地方？"]
    elif n < BEAT:
        lines = ["真正该加固的，", "是——"]
    elif n < 251:
        lines = ["没有弹孔的地方。"]
    else:
        lines = ["没回来的那些，", "你看不见。"]
    for j, s in enumerate(lines):
        draw.text((92, 1515 + j * 112), s, INK, font=TITLE, anchor="lt")
    if n == 299:
        draw.text((1008, 1840), "幸存者偏差", INK, font=SMALL, anchor="rb")
    return Image.blend(image, GRAIN, 0.045)


def impact(path):
    samples = np.zeros(10 * RATE)
    t = np.arange(RATE) / RATE
    phase = 2 * np.pi * (44 * t + 4 * (1 - np.exp(-31 * t)))
    sound = 0.82 * np.sin(phase) * np.exp(-6 * t) + 0.12 * np.random.default_rng(
        4
    ).normal(size=t.size) * np.exp(-95 * t)
    start = BEAT * RATE // FPS
    samples[start : start + RATE] = (
        sound * np.minimum(1, t * 1000) * np.minimum(1, (1 - t) * 20)
    )
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes((samples * 30000).astype("<i2").tobytes())


def montage(video):
    sheet = Image.new("RGB", (1592, 776), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((40, 20), "看不见的", font=font(20), fill="black")
    for i, (n, label) in enumerate(
        [(0, "返航"), (90, "机翼"), (210, "重拍"), (285, "消失")]
    ):
        x = 40 + 384 * i
        data = sp.check_output(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-ss",
                str(n / FPS),
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-vf",
                "scale=360:640:flags=lanczos",
                "-f",
                "image2pipe",
                "-c:v",
                "png",
                "-",
            ]
        )
        sheet.paste(Image.open(io.BytesIO(data)), (x, 96))
        draw.text((x, 62), f"{n/FPS:g} s   {label}", fill="black", font=font(14))
    sheet.save(OUT / "frames.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    video = OUT / "unseen.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / "hit.wav"
        impact(audio)
        with sp.Popen(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1080x1920",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-i",
                str(audio),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-movflags",
                "+faststart",
                str(video),
            ],
            stdin=sp.PIPE,
        ) as encoder:
            for n in range(10 * FPS):
                encoder.stdin.write(frame(n).tobytes())
        if encoder.returncode:
            raise RuntimeError("Encoding failed")
    montage(video)
