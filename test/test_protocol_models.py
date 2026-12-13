import pytest
from protocol_models import decode_uart_8n1, spi_mode0_expected


def test_uart_reference_decoder_decodes_lsb_first_8n1():
    frame = [1] * 4 + [0] * 521
    for bit in range(8):
        frame.extend([((0xA5 >> bit) & 1)] * 521)
    frame.extend([1] * 550)
    assert decode_uart_8n1(frame, bit_cycles=521) == 0xA5


def test_uart_reference_decoder_rejects_bad_stop():
    frame = [1] * 4 + [0] * 521
    frame.extend([1] * (8 * 521))
    frame.extend([0] * 521)
    with pytest.raises(ValueError, match="stop"):
        decode_uart_8n1(frame, bit_cycles=521)


def test_spi_mode0_model():
    mosi, rx = spi_mode0_expected(0xA5, [1, 0, 1, 1, 0, 0, 1, 0])
    assert mosi == [1, 0, 1, 0, 0, 1, 0, 1]
    assert rx == 0xB2
