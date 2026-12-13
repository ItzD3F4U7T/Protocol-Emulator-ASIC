; UART 8N1 transmitter on UO0, LSB-first, approximately 115.2 kbaud
; with a 60 MHz system clock (521 clk cycles per bit).
; Instruction overhead is included in the WAIT values: start interval is
; WAIT 519 + 2 cycles; data/stop intervals are WAIT 516 + 5 cycles.
    LDI R0, 0xA5
    LDI R2, 8
    LDI R3, 1
    OUTBIT R3, UO0       ; idle mark HIGH
    WAIT 5
    LDI R1, 0
    OUTBIT R1, UO0       ; start bit LOW
    WAIT 519
loop:
    OUTBIT R0, UO0       ; data bit
    SHR R0
    WAIT 516
    DEC R2
    JNZ R2, loop
    OUTBIT R3, UO0       ; stop bit HIGH
    WAIT 516
    HALT
