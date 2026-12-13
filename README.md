# PinForge — programmable protocol emulator ASIC

PinForge is an open-source, firmware-programmable digital-I/O engine targeting the Tiny Tapeout IHP 130 nm CMOS5L process and an 8×4 tile allocation.

**Current status: first RTL prototype, not yet tapeout-ready.** The repository now includes UART TX/RX and SPI mode-0 firmware examples, an assembler, an SPI-loader image generator, and Cocotb tests with independent UART/SPI reference models. RTL simulation, I2C, JTAG, trace capture, and CMOS5L physical validation remain outstanding.

## Design goals

- One programmable engine, not fixed UART/SPI/I2C peripheral blocks.
- Cycle-counted delays and deterministic instruction execution.
- Two-flop synchronized input sampling, output writes, bidirectional direction control and bit shifting.
- Host-side SPI loading after fabrication.
- Small RTL modules, independent protocol models and reproducible CI.

## Current implementation

- 64 × 16-bit instruction store (loaded over host SPI; intentionally not reset).
- Six-bit program counter and four 8-bit registers.
- 16-bit ISA with `LDI`, `OUT`, `DIR`, `IN`, `WAIT`, `SHL`, `SHR`, `JMP`, `JNZ`, `OUTBIT`, `INSHIFT`, `WAITPIN`, `DEC`, `OUTIO` and `HALT`.
- SPI mode-0 host loader with 32-bit frames; host SCK/MOSI temporarily use UIO0/UIO1, which return to firmware control when CS is released.
- Two-flop input synchronizers between the external protocol pins and the execution core.
- Cocotb tests for UART TX/RX and SPI mode 0 against independent protocol models.

See [docs/architecture.md](docs/architecture.md), [docs/isa.md](docs/isa.md), and [docs/verification.md](docs/verification.md).

## Build and test

```sh
pip install -r test/requirements.txt
cd test && make
cd ..
python -m pytest -q test/test_assembler.py
python tools/assembler.py programs/uart_tx_8n1.asm -o uart_tx.hex
python tools/upload_image.py programs/uart_tx_8n1.asm -o uart_tx.spi.bin
```

The RTL test requires Icarus Verilog and Cocotb. `src/config.json` targets a 16.6667 ns clock period to match the declared 60 MHz clock; physical timing must still be confirmed by the Tiny Tapeout flow. The external host must assert CS before driving UIO0/UIO1 as SCK/MOSI, and must return those host pins to high impedance before releasing CS. All programming frames are sent under one continuous CS assertion. The upload-image generator emits the 4-byte SPI frames for an external SPI-capable host; it does not directly control a GPIO adapter. The GDS workflow uses the Tiny Tapeout CMOS5L action; it has not yet been run for this repository. This project is based on the public [Tiny Tapeout IHP Verilog template](https://github.com/TinyTapeout/ttihp-verilog-template) (template main-branch tree snapshot used during setup: `3b87b05b738e62103995470f655c4d218d6407fb`).

## License

Apache-2.0. See [docs/template-origin.md](docs/template-origin.md) for template provenance.
