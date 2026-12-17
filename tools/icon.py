from pathlib import Path

from PIL import Image, ImageDraw

im = Image.new("RGBA", (256, 256))
p = ImageDraw.Draw(im)
p.rounded_rectangle((4, 4, 252, 252), 60, fill="#101A27")
p.arc((39, 39, 217, 217), -76, 248, fill="#6FE3BF", width=19)
p.line([(128, 77), (128, 131), (168, 153)], fill="#F3F6FA", width=16, joint="curve")
p.ellipse((119, 122, 137, 140), fill="#F3F6FA")
im.save(
    Path(__file__).resolve().parents[1] / "src" / "timer.ico",
    sizes=[(k, k) for k in [16, 24, 32, 48, 64, 128, 256]],
)
