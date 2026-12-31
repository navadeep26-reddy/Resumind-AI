"""Local English OCR. Only language data is fetched over the network."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageOps, UnidentifiedImageError

DATA = Path(__file__).resolve().parents[1] / "tessdata"
URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata"
DIGEST = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"


class OcrUnavailable(RuntimeError):
    pass


def ensure_language():
    model = DATA / "eng.traineddata"
    if not model.is_file():
        DATA.mkdir(exist_ok=True)
        with urlopen(URL, timeout=20) as response:
            data = response.read(6000000)
        if sha256(data).hexdigest() != DIGEST:
            raise OcrUnavailable()
        model.write_bytes(data)
    return DATA


def recognize(blob):
    import pymupdf
    try:
        with Image.open(BytesIO(blob)) as source:
            if source.width * source.height > 26000000:
                return ""
            image = ImageOps.exif_transpose(source).convert("RGBA")
            rgb = Image.new("RGB", image.size, "white")
            rgb.paste(image, mask=image.getchannel("A"))
            if rgb.height < 64 and rgb.width >= 48:
                factor = min(4, max(2, 64 // rgb.height))
                rgb = rgb.resize((rgb.width * factor, rgb.height * factor), Image.Resampling.LANCZOS)
                rgb = ImageOps.expand(rgb, border=16, fill="white")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return ""
    try:
        pixels = pymupdf.Pixmap(pymupdf.csRGB, *rgb.size, rgb.tobytes(), False)
        pixels.set_dpi(300, 300)
        pdf = pixels.pdfocr_tobytes(language="eng", tessdata=str(ensure_language()))
        with pymupdf.open(stream=pdf, filetype="pdf") as doc:
            return doc[0].get_text().strip()
    except Exception as exc:
        raise OcrUnavailable() from exc
