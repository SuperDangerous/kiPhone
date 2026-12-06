"""Neutral display frame at the native portrait resolution, for visualization."""

from PIL import Image, ImageDraw, ImageFont


def screen():
    img = Image.new("RGB", (480, 800), "#e9e9dc")
    d = ImageDraw.Draw(img)
    ink = "#202e30"
    for i in range(4):
        d.rectangle((34 + i * 11, 57 - i * 6, 41 + i * 11, 66), fill=ink)
    d.text((85, 53), "4G", anchor="lm", font=ImageFont.load_default(size=26), fill=ink)
    d.rounded_rectangle((399, 42, 438, 63), radius=4, outline=ink, width=3)
    d.rectangle((402, 46, 429, 59), fill=ink)
    d.rectangle((439, 48, 443, 57), fill=ink)
    d.rounded_rectangle((127, 254, 353, 416), radius=49, width=9, outline=ink)
    d.polygon([(163, 408), (159, 460), (219, 411)], fill=ink)
    for i, h in enumerate((18, 43, 70, 98, 70, 43, 18)):
        x = 170 + i * 23
        d.rounded_rectangle((x, 335 - h // 2, x + 9, 335 + h // 2), radius=4, fill=ink)
    d.text(
        (240, 529), "Ask", anchor="mm", font=ImageFont.load_default(size=66), fill=ink
    )
    return img
