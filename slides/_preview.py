"""Rough visual previewer for the generated PPTX.

Not a renderer: it approximates shape fills, text wrapping and table cells with
PIL so layout problems (text escaping a card, overlapping the footer) can be
spotted without LibreOffice. Font metrics are approximate, so treat small
differences as noise and gross ones as real.

    .venv/bin/python slides/_preview.py 1 3 7 8 10 11
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.dml import MSO_FILL
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN

EMU = 914400
W, H = 1280, 720
PX_PER_IN = W / 13.333
PT_PX = W / (13.333 * 72)

FONT_CACHE = {}


def font(size_pt):
    px = max(6, int(round(size_pt * PT_PX)))
    if px not in FONT_CACHE:
        FONT_CACHE[px] = ImageFont.load_default(size=px)
    return FONT_CACHE[px]


def rgb(color, default=(30, 30, 30)):
    try:
        c = color.rgb
        return (c[0], c[1], c[2])
    except Exception:
        return default


def px(v):
    return int(round(v / EMU * PX_PER_IN))


def wrap(draw, txt, fnt, max_w):
    words = txt.split(" ")
    lines, cur = [], ""
    for word in words:
        candidate = (cur + " " + word).strip()
        if draw.textlength(candidate, font=fnt) <= max_w or not cur:
            cur = candidate
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def draw_textframe(draw, shape):
    tf = shape.text_frame
    left, top = px(shape.left), px(shape.top)
    width, height = px(shape.width), px(shape.height)
    y = top
    for para in tf.paragraphs:
        runs = [r for r in para.runs if r.text]
        if not runs:
            continue
        size = max((r.font.size.pt if r.font.size else 14) for r in runs)
        fnt = font(size)
        body = "".join(r.text for r in runs)
        color = rgb(runs[0].font.color, (20, 20, 20))
        bold = any(r.font.bold for r in runs)
        spacing = para.line_spacing if isinstance(para.line_spacing, float) else 1.0
        for line in wrap(draw, body, fnt, width):
            if y + size * PT_PX > top + height + size * PT_PX:
                draw.text((left, y), "\u26a0 overflow", font=font(9), fill=(200, 0, 0))
                return
            draw.text((left, y), line, font=fnt, fill=color,
                      stroke_width=1 if bold else 0, stroke_fill=color)
            y += size * PT_PX * 1.25 * spacing
        gap = para.space_after.pt if para.space_after else 0
        y += gap * PT_PX


def render(slide, idx, outdir):
    img = Image.new("RGB", (W, H), (250, 251, 253))
    draw = ImageDraw.Draw(img)
    try:
        bg = slide.background.fill
        if bg.type == MSO_FILL.SOLID:
            img.paste(Image.new("RGB", (W, H), rgb(bg.fore_color, (255, 255, 255))), (0, 0))
    except Exception:
        pass

    for shape in slide.shapes:
        st = shape.shape_type
        if st == MSO_SHAPE_TYPE.TABLE:
            tbl = shape.table
            x, y = px(shape.left), px(shape.top)
            for ri, row in enumerate(tbl.rows):
                row_h = px(row.height)
                cx = x
                for ci, cell in enumerate(row.cells):
                    cw = px(tbl.columns[ci].width)
                    fill = (255, 255, 255)
                    try:
                        if cell.fill.type == MSO_FILL.SOLID:
                            fill = rgb(cell.fill.fore_color, (255, 255, 255))
                    except Exception:
                        pass
                    draw.rectangle([cx, y, cx + cw, y + row_h], fill=fill,
                                   outline=(226, 232, 240))
                    txt = cell.text_frame.text
                    runs = [r for p in cell.text_frame.paragraphs for r in p.runs]
                    size = runs[0].font.size.pt if runs and runs[0].font.size else 12
                    col = rgb(runs[0].font.color, (20, 20, 20)) if runs else (20, 20, 20)
                    fnt = font(size)
                    tw = draw.textlength(txt, font=fnt)
                    tx = cx + 8 if ci == 0 else cx + (cw - tw) / 2
                    draw.text((tx, y + (row_h - size * PT_PX) / 2), txt, font=fnt, fill=col)
                    cx += cw
                y += row_h
            continue

        if st == MSO_SHAPE_TYPE.AUTO_SHAPE:
            box = [px(shape.left), px(shape.top),
                   px(shape.left) + px(shape.width), px(shape.top) + px(shape.height)]
            fill = None
            try:
                if shape.fill.type == MSO_FILL.SOLID:
                    fill = rgb(shape.fill.fore_color, (240, 240, 240))
            except Exception:
                pass
            outline = None
            try:
                if shape.line.color and shape.line.width:
                    outline = rgb(shape.line.color, (200, 200, 200))
            except Exception:
                pass
            name = str(getattr(shape, "auto_shape_type", ""))
            if fill or outline:
                if "ROUNDED" in name:
                    draw.rounded_rectangle(box, radius=12, fill=fill, outline=outline)
                elif "ARROW" in name:
                    draw.polygon([(box[0], box[1] + (box[3] - box[1]) * 0.3),
                                  (box[0] + (box[2] - box[0]) * 0.6, box[1] + (box[3] - box[1]) * 0.3),
                                  (box[0] + (box[2] - box[0]) * 0.6, box[1]),
                                  (box[2], (box[1] + box[3]) / 2),
                                  (box[0] + (box[2] - box[0]) * 0.6, box[3]),
                                  (box[0] + (box[2] - box[0]) * 0.6, box[1] + (box[3] - box[1]) * 0.7),
                                  (box[0], box[1] + (box[3] - box[1]) * 0.7)], fill=fill)
                else:
                    draw.rectangle(box, fill=fill, outline=outline)

        if shape.has_text_frame and shape.text_frame.text.strip():
            draw_textframe(draw, shape)

    out = outdir / f"slide-{idx:02d}.png"
    img.save(out)
    return out


def main():
    wanted = {int(a) for a in sys.argv[1:]} if len(sys.argv) > 1 else None
    prs = Presentation("CloudGuard-Week1-Progress.pptx")
    outdir = Path("artifacts/deck-preview")
    outdir.mkdir(parents=True, exist_ok=True)
    made = []
    for idx, slide in enumerate(prs.slides, 1):
        if wanted and idx not in wanted:
            continue
        made.append(render(slide, idx, outdir))
    print("rendered:", ", ".join(p.name for p in made))

    # contact sheet of the rendered ones, 2 columns
    if len(made) > 1:
        cols = 2
        rows = (len(made) + cols - 1) // cols
        tw, th = W // 2, H // 2
        sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * th + (rows + 1) * 12),
                          (225, 229, 235))
        for i, p in enumerate(made):
            thr = Image.open(p).resize((tw, th))
            r, c = divmod(i, cols)
            sheet.paste(thr, (12 + c * (tw + 12), 12 + r * (th + 12)))
        sheet.save(outdir / "contact-sheet.png")
        print("contact sheet:", outdir / "contact-sheet.png")


if __name__ == "__main__":
    main()
