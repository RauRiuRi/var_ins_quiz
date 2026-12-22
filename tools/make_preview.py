#!/usr/bin/env python3
"""개별 스크린샷을 한 장의 미리보기(downloads/study/var_ins_quiz_preview.png)로 합친다."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

STUDY = Path(__file__).resolve().parent.parent.parent
FONT_R = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
FONT_B = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Bold.otf"
try:
    FB = ImageFont.truetype(FONT_B, 46)
except Exception:
    FB = ImageFont.truetype(FONT_R, 46)
FT = ImageFont.truetype(FONT_R, 28)
FS = ImageFont.truetype(FONT_R, 24)

SHOTS = [
    ("var_ins_quiz_01_home.png", "요약본 · AI 탭 6개"),
    ("var_ins_quiz_04_quiz_setup.png", "문제집 · 회차/파트/모드"),
    ("var_ins_quiz_06_instant_wrong.png", "즉시 채점 · 해설"),
    ("var_ins_quiz_07_result.png", "모의고사 채점 결과"),
]
W, H = 1360, 1080
img = Image.new("RGB", (W, H), (238, 242, 248))
d = ImageDraw.Draw(img)
d.text((60, 54), "변액보험 학습 — AI별 요약·문제·해설", font=FB, fill=(15, 27, 45))
d.text((62, 118), "피클 탭 120문항 · 1·2·3회차 · 파트별 · 즉시 채점 / 60분 모의고사 · 해설집 검색 · AI 새 40문항", font=FT, fill=(105, 118, 136))

tw, th = 300, 649
gap = 28
x = (W - (tw * 4 + gap * 3)) // 2
y = 200
for name, cap in SHOTS:
    src = Study = STUDY / name
    im = Image.open(src).convert("RGB").resize((tw, th), Image.LANCZOS)
    # 둥근 모서리
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=22, fill=255)
    # 그림자
    sh = Image.new("RGBA", (tw + 16, th + 20), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([8, 10, tw + 8, th + 14], radius=24, fill=(15, 27, 45, 38))
    img.paste(Image.alpha_composite(img.crop((x - 8, y - 10, x + tw + 8, y + th + 10)).convert("RGBA"), sh).convert("RGB"), (x - 8, y - 10))
    img.paste(im, (x, y), mask)
    d.text((x + 4, y + th + 18), cap, font=FS, fill=(61, 72, 92))
    x += tw + gap

out = STUDY / "var_ins_quiz_preview.png"
img.save(out)
print("saved", out)
