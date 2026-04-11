from PIL import Image
import io, fitz
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

SUPPORTED_CONVERSIONS = {
    'pdf'  : ['txt'],
    'jpg'  : ['png', 'pdf', 'grayscale'],
    'jpeg' : ['png', 'pdf', 'grayscale'],
    'png'  : ['jpg', 'pdf', 'grayscale'],
    'txt'  : ['pdf'],
}

def get_supported_formats():
    return SUPPORTED_CONVERSIONS

def convert_file(filename: str, data: bytes, target_format: str) -> tuple:
    """
    Convert file to target format
    Returns: (converted_bytes, output_filename)
    """
    fname = filename.lower()
    ext   = fname.rsplit('.', 1)[-1] if '.' in fname else ''
    base  = filename.rsplit('.', 1)[0]

    try:
        # ── PDF → TXT ─────────────────────────────────────────
        if ext == 'pdf' and target_format == 'txt':
            doc  = fitz.open(stream=data, filetype='pdf')
            text = '\n'.join(page.get_text() for page in doc)
            return text.encode('utf-8'), base + '.txt'

        # ── JPG/JPEG/PNG → PNG ────────────────────────────────
        elif ext in ('jpg', 'jpeg') and target_format == 'png':
            img = Image.open(io.BytesIO(data)).convert('RGBA')
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            return buf.getvalue(), base + '.png'

        # ── PNG → JPG ─────────────────────────────────────────
        elif ext == 'png' and target_format == 'jpg':
            img = Image.open(io.BytesIO(data)).convert('RGB')
            buf = io.BytesIO()
            img.save(buf, format='JPEG', quality=95)
            return buf.getvalue(), base + '.jpg'

        # ── JPG/PNG → PDF ─────────────────────────────────────
        elif ext in ('jpg', 'jpeg', 'png') and target_format == 'pdf':
            img = Image.open(io.BytesIO(data)).convert('RGB')
            buf = io.BytesIO()
            img.save(buf, format='PDF')
            return buf.getvalue(), base + '.pdf'

        # ── TXT → PDF ─────────────────────────────────────────
        elif ext == 'txt' and target_format == 'pdf':
            text  = data.decode('utf-8', errors='ignore')
            buf   = io.BytesIO()
            c     = canvas.Canvas(buf, pagesize=letter)
            w, h  = letter
            y     = h - 50
            for line in text.splitlines():
                if y < 50:
                    c.showPage()
                    y = h - 50
                c.drawString(50, y, line[:100])
                y -= 15
            c.save()
            return buf.getvalue(), base + '.pdf'

        # ── ANY IMAGE → GRAYSCALE ─────────────────────────────
        elif ext in ('jpg', 'jpeg', 'png') and target_format == 'grayscale':
            img = Image.open(io.BytesIO(data)).convert('L')
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            return buf.getvalue(), base + '_grayscale.png'

        else:
            raise ValueError(
                f"Unsupported conversion: .{ext} → {target_format}\n"
                f"Supported: {SUPPORTED_CONVERSIONS}"
            )

    except Exception as e:
        raise RuntimeError(f"Conversion failed: {e}")