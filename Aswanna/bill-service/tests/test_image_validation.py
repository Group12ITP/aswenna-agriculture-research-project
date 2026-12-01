import io
import os
import sys
from pathlib import Path
os.environ.setdefault('BILL_INTERNAL_TOKEN', 'test-secret-token')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
from fastapi.testclient import TestClient
from main import app, strip_exif

def test_png_signature_with_invalid_pixels_returns_400():
    response = TestClient(app).post('/scan-bill', content=b'\x89PNG\r\n\x1a\ninvalid',
        headers={'Content-Type': 'image/png', 'X-Internal-Token': os.environ['BILL_INTERNAL_TOKEN']})
    assert response.status_code == 400

def test_phone_exif_orientation_is_applied_before_metadata_is_removed():
    image = Image.new('RGB', (20, 10), 'white')
    exif = Image.Exif()
    exif[274] = 6
    source = io.BytesIO()
    image.save(source, format='JPEG', exif=exif)
    output = Image.open(io.BytesIO(strip_exif(source.getvalue())))
    assert output.size == (10, 20)
    assert not output.getexif()
