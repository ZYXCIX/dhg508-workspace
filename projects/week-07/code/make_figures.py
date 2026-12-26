"""Compose the report figures from generated images, sources and 3D renders.

Run from the project root after code/render_viewer.py:

    python code/make_figures.py

Outputs (git-tracked, small enough):
    research/outputs/images/comparison_informed_vs_naive.png
    research/outputs/images/sources_to_image.png
    research/outputs/3d/comparison_3d_plate.png
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_IMG = ROOT / "research" / "outputs" / "images"
OUT_3D = ROOT / "research" / "outputs" / "3d"
RAW_IMG = ROOT / "sources" / "raw" / "images"
SHOTS = OUT_3D / "screenshots"

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

INK = (27, 35, 48)
MUTED = (91, 102, 118)
RED = (158, 42, 34)
GOLD = (160, 108, 16)
BLUE = (24, 74, 140)
GREEN = (30, 110, 70)
BG = (247, 248, 250)
CARD = (255, 255, 255)
LINE = (219, 224, 232)


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def fit_cover(img: Image.Image, w: int, h: int) -> Image.Image:
    img = img.convert("RGB")
    iw, ih = img.size
    r = max(w / iw, h / ih)
    nw, nh = int(iw * r + 0.5), int(ih * r + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return img.crop((left, top, left + w, top + h))


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=font) <= max_w or not cur:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines


def draw_text_block(draw, x, y, text, font, fill, max_w, line_h=None, bold=False):
    line_h = line_h or int(font.size * 1.45)
    lines = wrap(draw, text, font, max_w)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_h
    return y


def pill(draw, x, y, text, font, bg, fg=(255, 255, 255), padx=18, pady=8):
    w = draw.textlength(text, font=font)
    h = font.size
    draw.rounded_rectangle([x, y, x + w + 2 * padx, y + h + 2 * pady], radius=(h + 2 * pady) // 2, fill=bg)
    draw.text((x + padx, y + pady - 2), text, font=font, fill=fg)
    return x + w + 2 * padx


# ---------------------------------------------------------------------------
# Figure 1: informed vs. words-alone images
# ---------------------------------------------------------------------------
def make_comparison():
    informed = Image.open(OUT_IMG / "fengtian_1420_informed.webp")
    naive = Image.open(OUT_IMG / "fengtian_naive.webp")

    W, H = 2400, 1400
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)

    d.text((60, 42), "明·奉天殿（1420）图像对比：有来源约束 vs. 仅凭文字", font=f(58, True), fill=INK)
    d.text((62, 118), "同一图像模型（openrouter/sourceful/riverflow-v2.7-pro）、同一 16:9 / 2K 设置；左图仅多出文字史料与 4 张参考图作为输入。",
           font=f(25), fill=MUTED)

    panel_w, panel_h = 1120, 630
    x_left, x_right = 60, 1220
    y_img = 180
    left = fit_cover(informed, panel_w, panel_h)
    right = fit_cover(naive, panel_w, panel_h)
    canvas.paste(left, (x_left, y_img))
    canvas.paste(right, (x_right, y_img))
    d.rectangle([x_left, y_img, x_left + panel_w, y_img + panel_h], outline=LINE, width=2)
    d.rectangle([x_right, y_img, x_right + panel_w, y_img + panel_h], outline=LINE, width=2)
    # panel letters
    pill(d, x_left + 18, y_img + 18, "A  有来源约束（本项目）", f(24, True), RED)
    pill(d, x_right + 18, y_img + 18, "B  仅凭一句话（无来源）", f(24, True), (70, 78, 92))

    y = y_img + panel_h + 24
    # prompts
    d.text((x_left, y), "输入：4 张参考图 + 约 300 词史料约束提示词（见 generation_log.md）", font=f(23, True), fill=RED)
    d.text((x_right, y), "输入：一句 21 词描述，无参考图", font=f(23, True), fill=(70, 78, 92))

    y += 46
    d.text((x_right, y + 0), "“A photorealistic front view of Fengtian Hall (奉天殿), the main hall of the", font=f(23), fill=INK)
    d.text((x_right, y + 33), "Forbidden City in Ming-dynasty China, under a clear sky.”", font=f(23), fill=INK)

    y_left = y + 2
    left_points = [
        ("●", GREEN, "正面平视、对称构图；主殿横贯高台，接近 30丈×15丈（≈95.1×47.55m）的体量感。"),
        ("●", GREEN, "竖匾“奉天殿”；两侧是低矮斜廊与配殿（康熙三十四年改建以前的格局），不是清代防火墙。"),
        ("●", GREEN, "以长陵祾恩殿照片约束明代九间重檐庑殿顶、朱柱、菱花槅扇与青绿彩画。"),
        ("!", RED, "仍被生成成 11 开间（文献为 9 开间）——模型落回了它熟悉的清太和殿立面节奏。"),
    ]
    yy = y_left
    for mark, col, txt in left_points:
        d.text((x_left, yy), mark, font=f(26, True), fill=col)
        yy = draw_text_block(d, x_left + 36, yy - 2, txt, f(23), INK, panel_w - 36, 36)
        yy += 12

    y_right = y + 84
    right_points = [
        ("×", RED, "3/4 俯视“旅游照”视角，不是正立面，无法用来核对开间与比例。"),
        ("×", RED, "实际上就是把现存的清太和殿搬来：清式立面、两侧高红墙/防火墙、院墙与配殿，没有 95m 级大体量的依据。"),
        ("△", GOLD, "匾额碰巧写成“奉天殿”，但字形略糊、边框为模型臆造。"),
        ("!", MUTED, "脊兽、斗栱细部、人物、光影与天气均为套路化补全，无史料依据。"),
    ]
    yy = y_right
    for mark, col, txt in right_points:
        d.text((x_right, yy), mark, font=f(26, True), fill=col)
        yy = draw_text_block(d, x_right + 36, yy - 2, txt, f(23), INK, panel_w - 36, 36)
        yy += 12

    d.line([(60, H - 92), (W - 60, H - 92)], fill=LINE, width=2)
    d.text((60, H - 74), "注：A 图的“11 开间”错误说明单靠提示词仍压不住模型的先验；因此我们又建了 9 开间的同尺度 3D 模型来强制执行文献数据（见 comparison_3d_plate.png）。",
           font=f(24), fill=MUTED)

    out = OUT_IMG / "comparison_informed_vs_naive.png"
    canvas.save(out)
    print("wrote", out, out.stat().st_size)


# ---------------------------------------------------------------------------
# Figure 2: sources -> image
# ---------------------------------------------------------------------------
def make_sources_figure():
    informed = Image.open(OUT_IMG / "fengtian_1420_informed.webp")

    W, H = 2400, 1520
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    d.text((60, 42), "哪些来源改变了画面？——来源 → 图像", font=f(56, True), fill=INK)
    d.text((62, 116), "左侧四张来源卡片分别约束比例、开间、侧翼布局与匾额形制；右侧是受这些来源约束后生成的 A 图。", font=f(25), fill=MUTED)

    cards = [
        (
            RAW_IMG / "lingendian_panorama_history_research.jpg",
            "长陵祾恩殿（1427，现存）",
            "明代九间、进深五间、重檐庑殿顶的实物类比；用于约束明代屋顶、朱柱、菱花槅扇与彩画，而不是照抄清太和殿。",
            GREEN,
        ),
        (
            RAW_IMG / "taihedian_front_n509fz_2022.jpg",
            "清太和殿现状照片（2022）",
            "只借用三层汉白玉台基、黄琉璃瓦、斗栱与色彩语法；提示词明确排除它的 11 间面阔、清匾与防火墙。",
            BLUE,
        ),
        (
            RAW_IMG / "taihedian_plaque_immrdrake_2010.jpg",
            "太和殿竖匾（公共领域）",
            "竖匾形制参照：蓝底金字、自上而下；题名按《明史》卷68 仍用“奉天殿”，不是“太和殿”。",
            GOLD,
        ),
        (
            None,
            "文献数字（文字卡片）",
            "《明世宗实录》卷470：“原旧广三十丈，深十五丈云” → 95.1×47.55m（≈4522㎡）。\n"
            "光明网/《紫禁城》：明代奉天殿面阔九间、进深五间。\n"
            "中新社 2020：康熙三十四年重建拆除两侧斜廊、改为防火墙。",
            RED,
        ),
    ]

    cw, ch = 520, 430
    positions = [(60, 180), (610, 180), (60, 640), (610, 640)]
    for (img_path, title, body, color), (x, y) in zip(cards, positions):
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=18, fill=CARD, outline=LINE, width=2)
        if img_path is not None:
            thumb = fit_cover(Image.open(img_path), cw - 28, 224)
            canvas.paste(thumb, (x + 14, y + 14))
            ty = y + 250
        else:
            d.rounded_rectangle([x + 14, y + 14, x + cw - 14, y + 238], radius=10, fill=(253, 246, 234))
            quote_lines = [
                "《明世宗实录》卷470：",
                "“原旧广三十丈，深十五丈云”",
                "→ 面阔约 95.1 m，进深约 47.55 m",
                "→ 面积约 4522 ㎡（今太和殿 2377 ㎡）",
            ]
            for i, line in enumerate(quote_lines):
                d.text((x + 34, y + 38 + i * 44), line, font=f(25 if i else 24, i == 0), fill=(90, 55, 10))
            ty = y + 250
        d.text((x + 18, ty), title, font=f(26, True), fill=color)
        draw_text_block(d, x + 18, ty + 40, body, f(20), INK, cw - 36, 31)

    # right: informed image + takeaways
    rx = 1180
    rw = W - rx - 60
    d.rounded_rectangle([rx, 180, rx + rw, H - 60], radius=20, fill=CARD, outline=LINE, width=2)
    thumb = fit_cover(informed, rw - 40, int((rw - 40) * 9 / 16))
    canvas.paste(thumb, (rx + 20, 200))
    d.text((rx + 24, 200 + thumb.size[1] + 22), "结果 A：有来源约束的“明·奉天殿”复原", font=f(30, True), fill=RED)
    notes = [
        ("1. 比例", "95.1×47.55m、约两倍于今太和殿的占地 → 主殿横向铺满台基，取正面平视。"),
        ("2. 侧翼", "“拆除斜廊改防火墙” → 画成低矮斜廊与配殿，而不是清代高红墙。"),
        ("3. 屋顶与细部", "祾恩殿 + 太和殿近景 → 明代九间重檐庑殿顶、朱柱槅扇、青绿彩画。"),
        ("4. 匾额", "“奉天殿”竖匾蓝底金字（不是“太和殿”）。"),
        ("局限", "模型仍把开间画成 11 间而非九间；装饰细节仍是清式先验，已用 3D 模型纠正。"),
    ]
    yy = 200 + thumb.size[1] + 76
    for head, body in notes:
        d.text((rx + 24, yy), head, font=f(25, True), fill=BLUE if head != "局限" else RED)
        yy = draw_text_block(d, rx + 24, yy + 36, body, f(22), INK, rw - 48, 34)
        yy += 16

    out = OUT_IMG / "sources_to_image.png"
    canvas.save(out)
    print("wrote", out, out.stat().st_size)


# ---------------------------------------------------------------------------
# Figure 3: 3D comparison plate
# ---------------------------------------------------------------------------
def make_3d_plate():
    front = Image.open(SHOTS / "clean_overview_front.png").convert("RGB")
    tq = Image.open(SHOTS / "clean_overview_threequarter.png").convert("RGB")

    # crop to content
    front_crop = front.crop((0, 245, 1600, 650))  # 1600 x 405
    tq_crop = tq.crop((40, 160, 1560, 860))       # 1520 x 700

    W = 2200
    margin = 50
    content_w = W - 2 * margin
    front_res = front_crop.resize((content_w, int(content_w * front_crop.height / front_crop.width)), Image.LANCZOS)
    tq_res = tq_crop.resize((content_w, int(content_w * tq_crop.height / tq_crop.width)), Image.LANCZOS)

    H = 120 + front_res.height + 70 + tq_res.height + 60
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)

    d.text((margin, 28), "同尺度 1:1 3D 对比：明·奉天殿（1420） vs 清·太和殿（1695）", font=f(46, True), fill=INK)
    d.text((margin + 2, 90), "1 单位 = 1 米，两殿并置于同一地面；程序化建模（Python/trimesh → GLB），three.js 渲染。",
           font=f(23), fill=MUTED)

    y1 = 132
    canvas.paste(front_res, (margin, y1))
    d.rectangle([margin, y1, margin + content_w, y1 + front_res.height], outline=LINE, width=2)
    # labels on the sky area
    s = content_w / 1600
    def label_box(x, y, title, sub, color):
        tw = max(d.textlength(title, font=f(25, True)), d.textlength(sub, font=f(19)))
        pad = 12
        d.rounded_rectangle([x - pad, y - 8, x + tw + pad, y + 64], radius=10, fill=(255, 255, 255))
        d.text((x, y - 2), title, font=f(25, True), fill=color)
        d.text((x, y + 33), sub, font=f(19), fill=MUTED)
    # hall centres in the 1600-wide clean front screenshot: Ming ~470 px, Qing ~1205 px
    label_box(int(300 * s), y1 + 12, "明·奉天殿（1420）", "95.1 × 47.55 m · 面阔九间 · 斜廊 + 配殿 · 约4522 ㎡", RED)
    label_box(int(1010 * s), y1 + 12, "清·太和殿（1695）", "63.96 × 37.2 m · 面阔十一间 · 防火墙 · 2377 ㎡", GOLD)

    y2 = y1 + front_res.height + 24
    d.text((margin, y2), "同一相机下的正立面：左殿宽度约为右殿的 1.49 倍；红墙代替了明代的低矮斜廊（康熙三十四年改建）。",
           font=f(23), fill=INK)
    y3 = y2 + 46
    canvas.paste(tq_res, (margin, y3))
    d.rectangle([margin, y3, margin + content_w, y3 + tq_res.height], outline=LINE, width=2)

    # labels in top area of 3/4 image
    label_box(int(160 * s), y3 + 20, "明·奉天殿", "九间 · 斜廊 · 体量更大", RED)
    label_box(int(1040 * s), y3 + 20, "清·太和殿", "十一间 · 防火墙 · 现存形制", GOLD)

    out = OUT_3D / "comparison_3d_plate.png"
    canvas.save(out)
    print("wrote", out, out.stat().st_size)


def make_closeup_plate():
    """2 x 2 plate of plaque and lattice-door close-ups."""
    items = [
        ("closeup_ming_plaque.png", "明·奉天殿 竖匾", "楷体繁体字形“奉天殿”；蓝底金字、回纹与如意云头金边（传统楷书，非现代黑体）。", RED),
        ("closeup_qing_plaque.png", "清·太和殿 满汉合璧如意云纹斗匾", "观者左为汉文楷书“太和殿”，右为竖排满文 amba hūwaliyambure deyen；红地金云纹斗匾，据澎湃新闻 2020 复原图。", GOLD),
        ("closeup_ming_doors.png", "明·奉天殿 隔扇门与横披窗", "每间四扇：槅心菱花格 + 绦环板 + 裙板团龙纹，配门簪、铺首衔环、面叶、抱框与门槛。", RED),
        ("closeup_qing_doors.png", "清·太和殿 隔扇门与横披窗", "与明代同等级隔扇做法；朱漆门框、金色格心与门钉/铺首，光线更接近现存太和殿旧照。", GOLD),
    ]
    W = 2400
    margin, gap = 50, 30
    cell_w = (W - 2 * margin - gap) // 2
    shot_h = 900
    img_h = int(cell_w * 9 / 16)
    cap_h = 92
    header_h = 120
    H = header_h + 2 * (img_h + cap_h + 20) + 20
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    d.text((margin, 30), "匾额与隔扇门细部（3D 模型截图）", font=f(46, True), fill=INK)
    d.text((margin + 2, 90), "传统楷书匾额、清代满汉合璧斗匾、三交六椀菱花意象格心与门簪/铺首/面叶等细部。", font=f(23), fill=MUTED)
    for i, (fn, title, body, color) in enumerate(items):
        col, row = i % 2, i // 2
        x = margin + col * (cell_w + gap)
        y = header_h + row * (img_h + cap_h + 20)
        im = Image.open(SHOTS / fn).convert("RGB")
        im = fit_cover(im, cell_w, img_h)
        canvas.paste(im, (x, y))
        d.rectangle([x, y, x + cell_w, y + img_h], outline=LINE, width=2)
        d.text((x, y + img_h + 8), title, font=f(26, True), fill=color)
        draw_text_block(d, x, y + img_h + 44, body, f(20), INK, cell_w, 28)
    out = OUT_3D / "plaque_door_closeups.png"
    canvas.save(out)
    print("wrote", out, out.stat().st_size)


def main():
    OUT_IMG.mkdir(parents=True, exist_ok=True)
    make_comparison()
    make_sources_figure()
    make_3d_plate()
    make_closeup_plate()


if __name__ == "__main__":
    main()
