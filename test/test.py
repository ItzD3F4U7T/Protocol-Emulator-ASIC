# SPDX-License-Identifier: Apache-2.0
"""PinForge RTL tests using independent software UART/SPI reference models."""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, Timer
from protocol_models import decode_uart_8n1, spi_mode0_expected

CS_N = 0
CMD_WRITE, CMD_RUN, CMD_STOP = 0xA5, 0x5A, 0x3C
CLK_PERIOD_NS = 16.668  # even picoseconds for a 50/50 clock; ~59.995 MHz


def host_frame(command: int, address: int = 0, instruction: int = 0) -> int:
    return ((command & 0xFF) << 24) | ((address & 0xFF) << 16) | (instruction & 0xFFFF)


async def send_frames(dut, frames, gpio_inputs=0, keep_selected=False):
    # Keep CS low for the whole command sequence (STOP, WRITE*, RUN).
    dut.ui_in.value = (1 << CS_N) | gpio_inputs
    dut.uio_in.value = 0
    await ClockCycles(dut.clk, 5)
    dut.ui_in.value = gpio_inputs
    await ClockCycles(dut.clk, 5)
    for frame in frames:
        for bit in range(31, -1, -1):
            mosi = ((frame >> bit) & 1) << 1
            dut.uio_in.value = mosi
            await ClockCycles(dut.clk, 4)
            dut.uio_in.value = mosi | 1
            await ClockCycles(dut.clk, 4)
            dut.uio_in.value = mosi
            await ClockCycles(dut.clk, 4)
    if keep_selected:
        dut.ui_in.value = gpio_inputs
        await ClockCycles(dut.clk, 6)
    else:
        dut.ui_in.value = (1 << CS_N) | gpio_inputs
        dut.uio_in.value = 0
        await ClockCycles(dut.clk, 6)


async def send_frame(dut, frame, gpio_inputs=0, keep_selected=False):
    await send_frames(dut, [frame], gpio_inputs, keep_selected)


async def load_program(dut, words):
    frames = [host_frame(CMD_STOP)]
    frames.extend(host_frame(CMD_WRITE, address, word) for address, word in enumerate(words))
    await send_frames(dut, frames)


async def reset_dut(dut):
    dut.ena.value = 1
    dut.ui_in.value = 1 << CS_N
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)


def start_clock(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())


@cocotb.test()
async def test_loader_and_safe_reset(dut):
    start_clock(dut)
    await reset_dut(dut)
    assert int(dut.uio_oe.value) == 0
    assert int(dut.uio_out.value) == 0
    # LDI R0, 1; OUTBIT R0, UO0; HALT.
    await load_program(dut, [0x1001, 0xA000, 0xF000])
    await send_frame(dut, host_frame(CMD_RUN), keep_selected=True)
    assert int(dut.uo_out.value) & 1 == 1
    dut.ui_in.value = 1 << CS_N
    dut.uio_in.value = 0
    await ClockCycles(dut.clk, 20)
    assert int(dut.uo_out.value) & 1 == 1


@cocotb.test()
async def test_uart_tx_against_reference_decoder(dut):
    start_clock(dut)
    await reset_dut(dut)
    words = [
        0x10A5, 0x1808, 0x1C01, 0xAC00, 0x5005, 0x1400,
        0xA400, 0x5207, 0xA000, 0x7000, 0x5204, 0xD800,
        0x9808, 0xAC00, 0x5204, 0xF000,
    ]
    await load_program(dut, words)
    await send_frame(dut, host_frame(CMD_RUN))
    samples = []
    for _ in range(7000):
        await ClockCycles(dut.clk, 1)
        await Timer(1, unit="ns")
        samples.append(int(dut.uo_out.value) & 1)
    assert decode_uart_8n1(samples, bit_cycles=521) == 0xA5


@cocotb.test()
async def test_uart_rx_against_reference_transmitter(dut):
    start_clock(dut)
    await reset_dut(dut)
    words = [0x1000, 0x1808, 0xC0C0, 0x5309, 0xB0E0,
             0x5205, 0xD800, 0x9804, 0x2000, 0xF000]
    await load_program(dut, words)
    await send_frame(dut, host_frame(CMD_RUN), gpio_inputs=(1 << 3))
    await ClockCycles(dut.clk, 12)
    # Independent 8N1 source, 521 clocks per bit, byte 0xA5 on UI3.
    dut.ui_in.value = 1 << CS_N
    await ClockCycles(dut.clk, 521)
    value = 0xA5
    for bit in range(8):
        level = (value >> bit) & 1
        dut.ui_in.value = (1 << CS_N) | (level << 3)
        await ClockCycles(dut.clk, 521)
    dut.ui_in.value = (1 << CS_N) | (1 << 3)
    await ClockCycles(dut.clk, 550)
    assert int(dut.uo_out.value) == 0xA5


@cocotb.test()
async def test_spi_mode0_master_against_reference(dut):
    start_clock(dut)
    await reset_dut(dut)
    words = [
        0x10A5, 0x1400, 0x1808, 0x1C01, 0xAD80, 0x1C00, 0xAC80,
        0xAD80, 0xA100, 0x5004, 0x1C01, 0xAC80, 0xB4C0, 0x5004,
        0x1C00, 0xAC80, 0x7000, 0xD800, 0x9808, 0x1C01, 0xAD80,
        0x18FF, 0xE400, 0x3800, 0xF000,
    ]
    await load_program(dut, words)
    miso_pattern = [1, 0, 1, 1, 0, 0, 1, 0]
    await send_frame(dut, host_frame(CMD_RUN), gpio_inputs=(miso_pattern[0] << 3))
    expected_mosi, expected_rx = spi_mode0_expected(0xA5, miso_pattern)
    observed_mosi = []
    previous_sck = 0
    for _ in range(700):
        await ClockCycles(dut.clk, 1)
        await Timer(1, unit="ns")
        pins = int(dut.uo_out.value)
        sck = (pins >> 1) & 1
        if previous_sck == 0 and sck == 1 and len(observed_mosi) < 8:
            observed_mosi.append((pins >> 2) & 1)
        elif previous_sck == 1 and sck == 0:
            next_bit = len(observed_mosi)
            if next_bit < 8:
                dut.ui_in.value = (1 << CS_N) | (miso_pattern[next_bit] << 3)
        previous_sck = sck
        if len(observed_mosi) == 8 and int(dut.uio_oe.value) == 0xFF:
            break
    assert observed_mosi == expected_mosi
    assert int(dut.uio_out.value) == expected_rx
    assert int(dut.uio_oe.value) == 0xFF
    assert (int(dut.uo_out.value) >> 3) & 1 == 1


@cocotb.test()
async def test_bidirectional_direction_register(dut):
    start_clock(dut)
    await reset_dut(dut)
    await load_program(dut, [0x1005, 0x3000, 0xF000])
    await send_frame(dut, host_frame(CMD_RUN))
    await ClockCycles(dut.clk, 20)
    assert int(dut.uio_oe.value) == 0x05
    await send_frame(dut, host_frame(0x00), keep_selected=True)
    assert int(dut.uio_oe.value) == 0
    dut.ui_in.value = 1 << CS_N
    dut.uio_in.value = 0
    await ClockCycles(dut.clk, 6)
    assert int(dut.uio_oe.value) == 0x05


@cocotb.test()
async def test_host_stop_command(dut):
    start_clock(dut)
    await reset_dut(dut)
    await load_program(dut, [0x8000])  # JMP 0: infinite loop.
    await send_frame(dut, host_frame(CMD_RUN))
    await ClockCycles(dut.clk, 10)
    await send_frame(dut, host_frame(CMD_STOP), keep_selected=True)
    assert (int(dut.uo_out.value) & 1) == 0
    dut.ui_in.value = 1 << CS_N
    dut.uio_in.value = 0
    await ClockCycles(dut.clk, 6)
    assert int(dut.uio_oe.value) == 0
