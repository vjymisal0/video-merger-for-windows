"""Generate src/assets/app.ico — a simple 'merge' mark (two clips -> one)."""
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 256
BG1 = (76, 139, 245)    # blue
BG2 = (45, 90, 190)     # darker blue
WHITE = (255, 255, 255)


def rounded(draw, box, radius, fill):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def make() -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Vertical gradient background on a rounded square.
    bg = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    for y in range(SIZE):
        t = y / SIZE
        c = tuple(int(BG1[i] + (BG2[i] - BG1[i]) * t) for i in range(3)) + (255,)
        bd.line([(0, y), (SIZE, y)], fill=c)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=52, fill=255)
    img.paste(bg, (0, 0), mask)

    # Two small film cells on the left merging into a play triangle on the right.
    rounded(d, [44, 78, 104, 124], 10, WHITE)          # top clip
    rounded(d, [44, 132, 104, 178], 10, WHITE)         # bottom clip
    d.polygon([(120, 100), (120, 156), (120, 100)], fill=WHITE)

    # Arrow merging into play button.
    d.line([(108, 101), (150, 128)], fill=WHITE, width=12)
    d.line([(108, 155), (150, 128)], fill=WHITE, width=12)
    d.polygon([(150, 96), (206, 128), (150, 160)], fill=WHITE)  # play triangle
    return img


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "src" / "assets" / "app.ico"
    out.parent.mkdir(parents=True, exist_ok=True)
    img = make()
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(out, format="ICO", sizes=sizes)
    print("wrote", out)


if __name__ == "__main__":
    main()
