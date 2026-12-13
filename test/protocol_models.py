"""Independent, small reference models for protocol-level RTL tests."""

def decode_uart_8n1(samples, bit_cycles=25):
    """Decode a single 8N1 frame from one sample per system clock."""
    start = None
    for index in range(1, len(samples)):
        if int(samples[index - 1]) == 1 and int(samples[index]) == 0:
            start = index
            break
    if start is None:
        raise ValueError("no UART start edge found")
    centre = bit_cycles // 2
    if int(samples[start + centre]) != 0:
        raise ValueError("invalid UART start bit")
    value = 0
    for bit_index in range(8):
        sample_at = start + bit_cycles * (bit_index + 1) + centre
        value |= int(samples[sample_at]) << bit_index
    stop_at = start + bit_cycles * 9 + centre
    if int(samples[stop_at]) != 1:
        raise ValueError("invalid UART stop bit")
    return value


def spi_mode0_expected(tx_byte, miso_bits):
    """Return expected LSB-first MOSI bits and left-shifted MSB-first RX byte."""
    if len(miso_bits) != 8 or any(int(bit) not in (0, 1) for bit in miso_bits):
        raise ValueError("MISO model requires exactly eight binary samples")
    mosi = [(tx_byte >> bit) & 1 for bit in range(8)]
    rx_value = 0
    for bit in miso_bits:
        rx_value = ((rx_value << 1) | int(bit)) & 0xFF
    return mosi, rx_value
