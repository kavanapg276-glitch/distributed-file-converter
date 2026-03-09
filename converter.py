from PIL import Image
import io, fitz  # fitz = PyMuPDF

def convert_file(filename: str, data: bytes, target_format: str) -> tuple[bytes, str]:
    """
    Convert file data and return (converted_bytes, output_filename)
    Supported conversions:
      - any image -> grayscale PNG
      - PDF -> TXT
      - TXT -> uppercase TXT (demo transform)
    """
    fname = filename.lower()

    try:
        # IMAGE TO GRAYSCALE
        if target_format == 'grayscale' and fname.endswith(('.png', '.jpg', '.jpeg', '.bmp')):
            img = Image.open(io.BytesIO(data)).convert('L')
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            return buf.getvalue(), filename.rsplit('.', 1)[0] + '_gray.png'

        # PDF TO TEXT
        elif target_format == 'txt' and fname.endswith('.pdf'):
            doc = fitz.open(stream=data, filetype='pdf')
            text = '\n'.join(page.get_text() for page in doc)
            return text.encode('utf-8'), filename.replace('.pdf', '.txt')

        # IMAGE RESIZE (to 50%)
        elif target_format == 'resize' and fname.endswith(('.png', '.jpg', '.jpeg')):
            img = Image.open(io.BytesIO(data))
            new_size = (img.width // 2, img.height // 2)
            img = img.resize(new_size)
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            return buf.getvalue(), filename.rsplit('.', 1)[0] + '_resized.png'

        # TEXT UPPERCASE
        elif target_format == 'uppercase' and fname.endswith('.txt'):
            return data.upper(), filename.replace('.txt', '_upper.txt')

        else:
            raise ValueError(f"Unsupported conversion: {filename} -> {target_format}")

    except Exception as e:
        raise RuntimeError(f"Conversion failed: {e}")