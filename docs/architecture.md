# PinForge v0.1 architecture freeze

This document records the initial architecture to keep RTL, firmware, tests and pinout aligned. Any future change to these decisions should be recorded as a design revision.

## Top-level blocks

1. **Host loader (`pinforge_host.v`)** receives SPI mode-0 frames, synchronizes CS/SCK/MOSI into `clk`, and emits program-write, start and stop pulses.
2. **Execution core (`pinforge_core.v`)** fetches 16-bit instructions from a 64-word program store and executes them. WAIT and WAITPIN can stall instruction progress.
3. **Pin wrapper (`project.v`)** maps the Tiny Tapeout pins, synchronizes protocol inputs, controls bidirectional output enables and multiplexes host status.

## Core resources

| Resource | v0.1 |
|---|---:|
| Program store | 64 × 16 bits |
| Program counter | 6 bits |
| General registers | 4 × 8 bits |
| Delay counter | 12 bits |
| Instruction width | 16 bits |
| Execution contexts | 1 |
| Clock configuration | 60 MHz |

The program store has one synchronous write port and an asynchronous instruction read. It is intentionally not reset: the host must load the instructions after power-up/reset before starting execution. Current RTL describes a register-array memory. Whether it maps to standard-cell flops or an SRAM macro is a physical-design decision to be made from CMOS5L synthesis reports; v0.1 does not assume an SRAM macro.

## Pin allocation

| Pad | Host selected (CS asserted) | Firmware mode (CS released) |
|---|---|---|
| `ui_in[0]` | Host CS_N input | Held HIGH by host / reserved |
| `ui_in[7:1]` | GPIO inputs | GPIO inputs |
| `uo_out[0]` | RUNNING status / MISO | GPIO output 0 |
| `uo_out[7:1]` | Retain output latch | GPIO outputs 1–7 |
| `uio[0]` | Host SCK input | Bidirectional GPIO 0 |
| `uio[1]` | Host MOSI input | Bidirectional GPIO 1 |
| `uio[7:2]` | High impedance | Bidirectional GPIO 2–7 |

All protocol inputs pass through two-flop synchronizers before the execution core samples them. This protects against metastability but adds fixed latency that firmware must account for. The host loader has separate synchronizers for CS/SCK/MOSI. While CS is asserted, the top level forces `uio_oe=0` and the core is held. The external host must release its SCK/MOSI drive before it deasserts CS; after CS is released, firmware regains all eight bidirectional pads.

`uio_oe` is active-high. Firmware implements open-drain signalling by keeping the corresponding `uio_out` data bit at zero and switching the output-enable bit between drive-low (1) and released/input (0). External pull-ups are required. Do not drive I2C HIGH push-pull.

## Host frame protocol

SPI mode 0, MSB first, active-low CS. Each 32-bit frame is:

`command[7:0] | address[7:0] | instruction[15:0]`

| Command | Value | Operation |
|---|---:|---|
| STOP | `0x3C` | Halt core and release outputs |
| WRITE | `0xA5` | Write one instruction to address 0–63; address upper two bits must be zero |
| RUN | `0x5A` | Set PC=0 and start execution |

A complete update is sent under one continuous CS assertion: STOP, then all WRITE frames, optionally RUN, then release CS. The loader resets its 32-bit frame counter after each frame without requiring CS to toggle. `uo_out[0]` returns the RUNNING status while the host is selected; it is not a program-memory readback channel.

## Known limitations

- One execution engine; no parallel state machines in this revision.
- No program-memory readback, IRQ/event queue or instruction-level capture unit.
- WAITPIN has no timeout.
- No I2C or JTAG firmware yet.
- No timing, area, GDS, gate-level or precheck claims until the official flow produces reports.
