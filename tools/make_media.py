"""Build docs/demo.gif and docs/capture.png from a real run of vetolic.

Usage: python tools/make_media.py /path/to/vetolic examples/demo-project

The command runs inside a pseudo terminal, so the tool prints exactly what it
prints in a real terminal (colors included). The captured bytes are then
drawn with Pillow, line by line. Nothing is typed in by hand.
Needs Pillow (not a dependency of vetolic).
"""

import fcntl
import os
import pty
import re
import struct
import sys
import termios

from PIL import Image, ImageDraw, ImageFont

COLS, ROWS = 90, 50
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SIZE = 18
BG, FG = (13, 17, 23), (230, 237, 243)
PALETTE = {"31": (255, 123, 114), "33": (242, 204, 96), "36": (86, 212, 221)}
DIM = (160, 168, 178)


def capture(exe, path):
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.pop("NO_COLOR", None)
        os.execv(exe, [exe, path])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    data = b""
    while True:
        try:
            chunk = os.read(fd, 4096)
        except OSError:
            break
        if not chunk:
            break
        data += chunk
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    return data.decode().replace("\r\n", "\n"), code


def parse(line):
    """Return [(text, color, bold)] from one line with SGR escapes."""
    spans, color, bold, pos = [], FG, False, 0
    for m in re.finditer(r"\x1b\[([0-9;]*)m", line):
        if m.start() > pos:
            spans.append((line[pos:m.start()], color, bold))
        pos = m.end()
        for code in (m.group(1) or "0").split(";"):
            if code == "0":
                color, bold = FG, False
            elif code == "1":
                bold = True
            elif code == "2":
                color = DIM
            elif code in PALETTE:
                color = PALETTE[code]
            else:
                raise SystemExit("unhandled escape code: " + code)
    if pos < len(line):
        spans.append((line[pos:], color, bold))
    return spans


def render(lines, font, bold, cw, lh, height):
    img = Image.new("RGB", (COLS * cw + 40, height), BG)
    d = ImageDraw.Draw(img)
    for row, spans in enumerate(lines):
        x = 20
        for text, color, is_bold in spans:
            d.text((x, 16 + row * lh), text, font=bold if is_bold else font, fill=color)
            x += cw * len(text)
    return img


def main(exe, path):
    out, code = capture(exe, path)
    body = [parse(l) for l in out.rstrip("\n").split("\n")]
    prompt = [("$ ", (126, 231, 135), True)]
    cmd = "vetolic " + path
    font, bold = ImageFont.truetype(FONT, SIZE), ImageFont.truetype(BOLD, SIZE)
    cw = round(font.getlength("M"))
    lh = SIZE + 6
    tail = [[], prompt + [("echo $?", FG, False)], [(str(code), FG, False)]]
    total = 1 + len(body) + len(tail)
    height = 32 + total * lh
    frames, durations = [], []

    def add(lines, ms):
        frames.append(render(lines, font, bold, cw, lh, height))
        durations.append(ms)

    add([prompt], 600)
    for n in range(2, len(cmd) + 1, 3):
        add([prompt + [(cmd[:n], FG, False)]], 70)
    typed = [prompt + [(cmd, FG, False)]]
    add(typed, 500)
    shown = list(typed)
    for i in range(0, len(body), 3):
        shown += body[i:i + 3]
        add(shown, 160)
    add(shown + tail[:1], 600)
    final = shown + tail
    add(final, 4000)
    os.makedirs("docs", exist_ok=True)
    frames[-1].save("docs/capture.png", optimize=True)
    ref = frames[-1].quantize(128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = [f.quantize(palette=ref, dither=Image.Dither.NONE) for f in frames]
    pal[0].save("docs/demo.gif", save_all=True, append_images=pal[1:],
                duration=durations, loop=0, optimize=True)
    print("frames:", len(frames), "size:", frames[-1].size, "exit code:", code)


if __name__ == "__main__":
    main(*sys.argv[1:3])
