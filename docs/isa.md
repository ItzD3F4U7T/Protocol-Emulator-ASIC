# PinForge v0.1 instruction set

All instructions are 16 bits: `opcode[15:12]`, `register[11:10]` where applicable, and operation-specific fields. There are four 8-bit registers R0–R3 and a 64-word program store.

| Opcode | Mnemonic | Encoding / behaviour |
|---|---|---|
| 0 | NOP | No operation |
| 1 | LDI Rd, imm8 | Rd ← imm8 |
| 2 | OUT Rd | Dedicated outputs ← Rd |
| 3 | DIR Rd | Bidirectional output enables ← Rd |
| 4 | IN Rd, UI0 / IO0 | Read full input bank into Rd |
| 5 | WAIT n | Insert n additional system-clock cycles; WAIT 0 means one |
| 6 | SHL Rd | Rd ← Rd << 1 |
| 7 | SHR Rd | Rd ← Rd >> 1 |
| 8 | JMP addr | Absolute 6-bit program-word address |
| 9 | JNZ Rd, addr | Jump when Rd is nonzero |
| A | OUTBIT Rd, UOx | Write Rd[0] to dedicated output x |
| B | INSHIFT Rd, UIx / IOx [, LEFT/RIGHT] | Sample one pin and shift into Rd |
| C | WAITPIN UIx/IOx, level | Stall until selected synchronized input reaches level |
| D | DEC Rd | Decrement Rd modulo 256 |
| E | OUTIO Rd | Bidirectional output data latch ← Rd |
| F | HALT | Stop execution |

`WAIT n` consumes its own instruction cycle plus n additional cycles. Ordinary instructions take one clock. Branch targets are absolute 6-bit program word addresses. `JNZ` tests an 8-bit register. `DEC` wraps modulo 256.

For open-drain use, write zero to the UIO output data bit and set its UIO output-enable bit to one to pull LOW. Clear the output-enable bit to release the line. External pull-ups are required.

## Host loader

SPI mode 0, MSB first, active-low CS. Each 32-bit frame is:

`command[7:0] | address[7:0] | instruction[15:0]`

- `A5`: write instruction to address 0..63 (upper two address bits must be zero).
- `5A`: start execution at PC=0.
- `3C`: stop execution.

Safe update sequence: assert CS once, send STOP, send all WRITE frames, optionally send RUN, then release CS. Do not deassert CS between frames; the core is held while the host owns the interface. The upload-image tool emits exactly this STOP → WRITE* → RUN sequence.
