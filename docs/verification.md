# Verification plan and current evidence

## Test layers

| Layer | Test | Current artifact |
|---|---|---|
| Python tools | ISA assembly, label resolution, instruction encoding | `test/test_assembler.py` |
| Loader format | STOP/WRITE/RUN byte stream, 64-word bound | `test/test_upload_image.py` |
| Protocol reference | UART 8N1 decoder, SPI bit-order/reference shifting | `test/protocol_models.py`, `test/test_protocol_models.py` |
| RTL host loader | Frames sent through physical-pin interface in Cocotb | `test/test.py` |
| RTL execution | Program write, start, UART TX/RX, SPI mode 0, direction and STOP | `test/test.py` |
| Gate level | Tiny Tapeout `gl_test` workflow | `.github/workflows/gds.yaml` |
| Physical | CMOS5L GDS and Tiny Tapeout precheck | `.github/workflows/gds.yaml` |

## Test intent

- UART TX: capture UO0 once per system-clock cycle and decode the 8N1 frame with the independent software decoder.
- UART RX: drive a 521-clock-per-bit 8N1 frame (0xA5) onto UI3 and check the received byte.
- SPI mode 0: observe MOSI on SCK rising edges, drive MISO before its sampling edge and verify the receive mailbox.
- Host loader: test serial frame decoding, program writes, RUNNING status, STOP and release of UIO pads.
- Direction control: verify UIO output-enable writes and that UIO pads are released when the host takes ownership.

## Local verification status

The Python assembler, upload-image and independent protocol-model tests have been run in the authoring environment. RTL simulation has not been run in that environment because Icarus Verilog and Cocotb are not installed. The GitHub Actions workflow is configured to install Icarus and Cocotb and run the RTL tests, but it must pass on the published repository. CMOS5L synthesis, place-and-route, GDS, precheck and gate-level simulation have not yet been verified.

Do not mark the design tapeout-ready until CI and Tiny Tapeout GDS/precheck pass and mapped-area/timing issues have been addressed.
