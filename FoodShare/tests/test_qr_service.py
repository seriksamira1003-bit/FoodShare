"""QR генераторы мен суреттен оқуды желісіз тексеру."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from services.qr_service import qr_png_bytes, read_qr_image


class QRServiceTests(unittest.TestCase):
    def test_encode_decode_round_trip(self):
        token = "FS5-aBc123_xyz123-aBc123xyz"
        data = qr_png_bytes(token)
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pickup.png"
            path.write_bytes(data)
            self.assertEqual(read_qr_image(path), token)

    def test_no_personal_text_encoded(self):
        for text in ("+77011234567", "customer@example.com", "https://example.com", "FS5-tiny"):
            with self.assertRaises(ValueError):
                qr_png_bytes(text)

    def test_blank_image_and_unknown_file_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            blank = Path(folder) / "blank.png"
            Image.new("RGB", (150, 150), "white").save(blank)
            with self.assertRaises(ValueError):
                read_qr_image(blank)
            with self.assertRaises(ValueError):
                read_qr_image(Path(folder) / "missing.jpg")

    def test_ambiguous_two_codes_rejected(self):
        images = [Image.open(BytesIO(qr_png_bytes("FS5-" + letter * 24))).convert("RGB")
                  for letter in ("a", "b")]
        canvas = Image.new("RGB", (images[0].width * 2 + 50, images[0].height), "white")
        canvas.paste(images[0], (0, 0))
        canvas.paste(images[1], (images[0].width + 50, 0))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "two.png"
            canvas.save(path)
            with self.assertRaises(ValueError):
                read_qr_image(path)


if __name__ == "__main__":
    unittest.main()
