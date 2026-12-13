from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from assembler import assemble


def test_uart_example_encodes_expected_words():
    words = assemble((ROOT / "programs/uart_tx_8n1.asm").read_text())
    assert words == [
        0x10A5, 0x1808, 0x1C01, 0xAC00, 0x5005, 0x1400,
        0xA400, 0x5207, 0xA000, 0x7000, 0x5204, 0xD800,
        0x9808, 0xAC00, 0x5204, 0xF000,
    ]


def test_spi_program_encodes_controller_and_result_mailbox():
    words = assemble((ROOT / "programs/spi_mode0_master.asm").read_text())
    assert words == [
        0x10A5, 0x1400, 0x1808, 0x1C01, 0xAD80, 0x1C00, 0xAC80,
        0xAD80, 0xA100, 0x5004, 0x1C01, 0xAC80, 0xB4C0, 0x5004,
        0x1C00, 0xAC80, 0x7000, 0xD800, 0x9808, 0x1C01, 0xAD80,
        0x18FF, 0xE400, 0x3800, 0xF000,
    ]
    assert len(words) <= 64


def test_uart_rx_program_encoding():
    words = assemble((ROOT / "programs/uart_rx_8n1.asm").read_text())
    assert words == [0x1000, 0x1808, 0xC0C0, 0x5309, 0xB0E0,
                     0x5205, 0xD800, 0x9804, 0x2000, 0xF000]


def test_uart_rx_uses_lsb_first_shift_direction():
    words = assemble((ROOT / "programs/uart_rx_8n1.asm").read_text())
    assert 0 < len(words) <= 64
    assert words[4] == 0xB0E0


def test_label_resolution_and_waitpin():
    source = """\
        WAITPIN UI3, 0
    again:
        WAIT 7
        JNZ R2, again
        HALT
    """
    assert assemble(source) == [0xC0C0, 0x5007, 0x9801, 0xF000]
