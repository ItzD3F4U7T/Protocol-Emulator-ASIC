from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from assembler import assemble
from upload_image import build_upload_image


def test_upload_image_writes_addressed_words_and_run_command():
    words = assemble("LDI R0, 0xA5\nHALT\n")
    image = build_upload_image(words)
    assert image == bytes([
        0x3C, 0, 0, 0,
        0xA5, 0, 0x10, 0xA5,
        0xA5, 1, 0xF0, 0x00,
        0x5A, 0, 0, 0,
    ])


def test_upload_image_rejects_oversize_program():
    try:
        build_upload_image([0] * 65)
    except ValueError as exc:
        assert "64" in str(exc)
    else:
        raise AssertionError("oversize program was not rejected")
