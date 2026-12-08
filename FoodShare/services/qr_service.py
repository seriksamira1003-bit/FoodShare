"""QR жасау және суреттен оқу. Жеке деректер кодқа енгізілмейді.

QR ішінде тек кездейсоқ FS5 идентификаторы болады. Бұл модуль тапсырыс
құқықтарын тексермейді; оны storage/reservations.py SQLite транзакциясында
орындайды. Суретті оқу желіге сұрау жібермейді.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re


TOKEN = re.compile(r"FS5-[A-Za-z0-9_-]{16,128}\Z")
MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 20_000_000


def qr_png_bytes(token: str) -> bytes:
    """Берілген тапсырыс кодының жоғары контрастты PNG суретін қайтару."""
    import qrcode

    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        raise ValueError("Invalid pickup code.")
    code = qrcode.QRCode(
        version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10, border=4,
    )
    code.add_data(token)
    code.make(fit=True)
    image = code.make_image(fill_color="black", back_color="white")
    result = BytesIO()
    image.save(result, format="PNG")
    return result.getvalue()


def read_qr_image(path: str | Path) -> str:
    """PNG/JPEG/WebP ішінен бір FoodShare QR кодын оқу.

    Бірнеше код болса, қате таңдау жасалмайды: пайдаланушы бір кодты сурет
    таңдауы керек. Камера да, бұлтқа жүктеу де қолданылмайды.
    """
    from PIL import Image, UnidentifiedImageError
    import zxingcpp

    file = Path(path)
    if (file.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}
            or not file.is_file() or file.stat().st_size > MAX_BYTES):
        raise ValueError("Choose a PNG, JPG or WebP image smaller than 12 MB.")
    try:
        with Image.open(file) as source:
            if source.width * source.height > MAX_PIXELS:
                raise ValueError("QR image resolution is too large.")
            picture = source.convert("RGB")
            found = zxingcpp.read_barcodes(picture, formats=zxingcpp.BarcodeFormat.QRCode)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("This QR image cannot be opened.") from error
    tokens = {item.text.strip() for item in found
              if item.valid and TOKEN.fullmatch(item.text.strip())}
    if not tokens:
        raise ValueError("FoodShare QR code not found in this image.")
    if len(tokens) != 1:
        raise ValueError("Choose an image containing only one FoodShare QR code.")
    return tokens.pop()
