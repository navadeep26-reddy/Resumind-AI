"""Read page pixels independently of any existing searchable text."""
from io import BytesIO
from difflib import SequenceMatcher
import re
from PIL import Image
from .resume_parser import pymupdf as pdf


def image_page(page):
    # Word converters can retain whitespace, isolated page numbers or bullets.
    raw = page.get_text().strip()
    return not raw or (len(raw) < 32 and bool(page.get_image_info()))


def raster(page):
    w, h = page.rect.width, page.rect.height
    scale = min(4, (12000000 / (w*h)) ** .5)
    pix = page.get_pixmap(matrix=pdf.Matrix(scale, scale), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples), scale


def read_words(engine, image, *, refine=True):
    from tesserocr import RIL, iterate_level
    engine.SetImage(image)
    engine.Recognize()
    iterator = engine.GetIterator()
    words = []
    if not iterator:
        return words
    line = -1
    current = None
    for symbol in iterate_level(iterator, RIL.SYMBOL):
        if symbol.IsAtBeginningOf(RIL.TEXTLINE):
            line += 1
        if symbol.IsAtBeginningOf(RIL.WORD):
            value = (symbol.GetUTF8Text(RIL.WORD) or "").strip()
            bounds = symbol.BoundingBox(RIL.WORD)
            current = None
            if value and bounds and bounds[2] > bounds[0] and bounds[3] > bounds[1]:
                current = dict(text=value, bounds=bounds, line=line, chars=[],
                               confidence=round(symbol.Confidence(RIL.WORD)))
                words.append(current)
        if current is not None:
            current["chars"].append(symbol.BoundingBox(RIL.SYMBOL))
    if refine and len(words)>30:
        # Compare at a second resolution. Never fill in facts from a dictionary.
        small = image.resize((round(image.width*.75),round(image.height*.75)),Image.Resampling.LANCZOS)
        alt = read_words(engine,small,refine=False)
        from .editor import JOIN
        for word in words:
            x,y,r,b = word["bounds"]
            matches = [w for w in alt if abs(w["bounds"][0]/.75-x)<6 and abs(w["bounds"][1]/.75-y)<6]
            if not matches:
                continue
            other = matches[0]
            a,c = word["text"],other["text"]
            if (len(a)==len(c) and SequenceMatcher(None,a,c).ratio()>=.7 and
                    (other["confidence"]>word["confidence"]+5 or
                     (JOIN.search(c) and not JOIN.search(a) and word["confidence"]<60))):
                word.update(text=c,confidence=other["confidence"])
            if JOIN.search(word["text"]) and JOIN.search(c):
                word["corroborated"] = True
    vocabulary = {w["text"].strip(".,;:") for w in words}
    for w in words:
        # Common OCR confusions in technical terms. Only use a spelling that
        # is independently present on this page, not a new skill.
        for pattern, label in [(r"\bSOLite", "SQLite"),(r"\bIITML\b","HTML"),
                               (r"\bOpenC[IlT]\b","OpenCV"),(r"\bAl\b","AI")]:
            if label in vocabulary:
                w["text"] = re.sub(pattern,label,w["text"])
    return words


def lines(words):
    from itertools import groupby
    for _, group in groupby(words, key=lambda word:word["line"]):
        row = list(group)
        boxes = [word["bounds"] for word in row]
        x, y, r, b = zip(*boxes)
        yield " ".join(word["text"] for word in row), (min(x), min(y), max(r), max(b))


def gap_plan(image, word, row, split):
    """Locate a clear vertical seam between glyphs and room to move the suffix."""
    chars = word["chars"]
    if not 0 < split < len(chars) or not chars[split-1] or not chars[split]:
        return
    left, top, right, bottom = word["bounds"]
    height = bottom-top
    if height < 12:
        return
    # Use the symbol edge, with a font-width estimate for overlapping OCR boxes.
    a, b = chars[split-1][2], chars[split][0]
    boundary = (a+b)//2
    # A seam cannot be trusted if the two glyph boxes overlap. Guessing from
    # font widths can cut the final character of the left word; let scan_words
    # use its safe whole-word replacement path instead.
    if a > b:
        return
    if min(a-chars[split-1][0], chars[split][2]-b) < height*.25:
        value = word["text"]
        share = pdf.get_text_length(value[:split],fontname="tibo")/pdf.get_text_length(value,fontname="tibo")
        boundary = round(left+share*(right-left))
    suffix = [w["bounds"] for w in row if w["bounds"][2] >= right]
    end = max(box[2] for box in suffix)
    if end-boundary > image.width*.83:
        return
    y = min(box[1] for box in suffix)
    bottom = max(box[3] for box in suffix)
    if bottom-y > height*1.9:
        return
    gap = max(5,round(height*.44))
    end += 3
    if end+gap >= image.width or y < 3 or bottom+3 >= image.height:
        return
    strip = image.crop((left,y-2,end+gap,bottom+2)).convert("L")
    if strip.crop((end-left,0,strip.width,strip.height)).getextrema()[0]<220:
        return
    for edge in (0,strip.height-1):
        if strip.crop((boundary-left,edge,strip.width,edge+1)).getextrema()[0]<185:
            return
    radius = max(4,round(height*.48))
    def score(x):
        column = strip.crop((x-left,0,x-left+1,strip.height))
        return sum(255-v for v in column.get_flattened_data()) + abs(x-boundary)*21
    cut = min(range(max(left+2,boundary-radius),min(right-1,boundary+radius)),key=score,default=None)
    if cut is None or score(cut)>height*26:
        return
    # Italic category labels may overlap horizontally with the preceding run.
    # Separate the two ink colours instead of slicing through either glyph.
    region = image.crop((cut-radius,y-2,cut+radius,bottom+2))
    colours = list(region.get_flattened_data())
    coloured = [i%region.width for i,p in enumerate(colours) if max(p)-min(p)>25]
    if (len(coloured)>height and min(coloured)>1 and max(coloured)>radius
            and strip.crop((cut-left,0,cut-left+1,strip.height)).getextrema()[0]<222):
        return cut-radius,y-2,end,bottom+2,gap,region.width
    if strip.crop((cut-left,0,cut-left+1,strip.height)).getextrema()[0]<180:
        return
    return cut, y-2, end, bottom+2, gap,0


def add_gap(image, plan):
    x,y,r,b,gap,overlap = plan
    suffix = image.crop((x,y,r,b))
    if overlap:
        prefix = suffix.crop((0,0,overlap,b-y))
        for j in range(prefix.height):
            for i in range(overlap):
                pixel = prefix.getpixel((i,j))
                if max(pixel)-min(pixel)>1 or (min(pixel)>220 and i>=overlap//2):
                    prefix.putpixel((i,j),(255,255,255))
                else:
                    suffix.putpixel((i,j),(255,255,255))
    image.paste("white",(x,y,x+gap,b))
    image.paste(suffix,(x+gap,y))
    if overlap:
        from PIL import ImageChops
        image.paste(ImageChops.darker(prefix,image.crop((x,y,x+overlap,b))),(x,y))


def searchable(page, image, words):
    """Embed exactly the rendered page and an invisible OCR layer at matching positions."""
    buf = BytesIO()
    image.save(buf,format="PNG")
    page.insert_image(page.rect,stream=buf.getvalue(),keep_proportion=False)
    sx,sy = page.rect.width/image.width,page.rect.height/image.height
    font = pdf.Font("tiro")
    for text,(x,y,r,b) in lines(words):
        if not text.strip() or r<=x or b<=y:
            continue
        size = (b-y)*sy
        origin = pdf.Point(x*sx,(b-.18*(b-y))*sy)
        writer = pdf.TextWriter(page.rect)
        writer.append(origin,text,font=font,fontsize=size)
        factor = (r-x)*sx/max(.001,font.text_length(text,fontsize=size))
        writer.write_text(page,render_mode=3,morph=(origin,pdf.Matrix(factor,1)))
