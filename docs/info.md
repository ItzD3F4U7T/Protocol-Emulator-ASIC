## How it works

PinForge is a 16-bit microcoded digital-I/O engine intended to execute firmware-defined serial protocols. The first prototype contains a 64-word instruction store, six-bit program counter, four 8-bit registers, cycle timer, input sampling, output control, bidirectional direction control and a simple SPI program loader.

The host loader uses SPI mode 0, MSB first, with `ui_in[0]` as active-low chip select, `uio_in[0]` as clock and `uio_in[1]` as MOSI. The top level releases all UIO output enables while the host is selected, then returns those pads to firmware control after CS is released. Each frame is 32 bits: command byte, address byte, 16-bit instruction. Multiple frames may be clocked under one continuous CS assertion so the core stays held while program memory is replaced.

While the host is selected, `uo_out[0]` reports the core RUNNING state. When the host is deselected, all eight `uo_out` pins are available to the running program. The eight `uio` pins are bidirectional; `uio_oe` is active-high. Open-drain signalling is performed in firmware by keeping output data low and switching output enable between drive-low and released/input. External pull-ups are required for buses such as I2C.

The instruction store is intentionally not reset. ASIC flops do not have a guaranteed power-up value, so firmware must load every instruction it will execute after reset or power cycling. Reset clears the execution state, registers and outputs.

## How to test

Run `cd test && make`. The Cocotb testbench loads instructions through the same serial host interface used on the chip. Tests cover program loading, execution, bidirectional direction control, stopping, UART TX/RX and SPI mode 0 against independent software reference models. GitHub Actions runs RTL simulation; the Tiny Tapeout GDS workflow additionally performs CMOS5L physical design, precheck and gate-level simulation.

The sample firmware includes `programs/uart_tx_8n1.asm`, `programs/uart_rx_8n1.asm` and `programs/spi_mode0_master.asm`. UART examples use 521 core clocks per bit, approximately 115.2 kbaud at 60 MHz. The assembler is `tools/assembler.py`; `tools/upload_image.py` generates the SPI byte stream for a host controller.

## External hardware

A host SPI controller is needed to load programs. I2C requires external pull-ups. Any protocol needing voltage translation or bus termination requires appropriate external circuitry. The Tiny Tapeout tile has digital I/O only; no analog pads are assumed.
