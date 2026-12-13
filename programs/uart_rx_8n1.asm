; UART 8N1 receiver on UI3, LSB-first, approximately 115.2 kbaud
; with a 60 MHz system clock (521 clk cycles per bit).
; Detect start through the two-flop input synchronizer, sample bit 0 near
; its centre, then sample each subsequent data bit 521 cycles apart.
; INSHIFT RIGHT reconstructs normal byte order.
    LDI R0, 0
    LDI R2, 8
    WAITPIN UI3, 0
    WAIT 777
loop:
    INSHIFT R0, UI3, RIGHT
    WAIT 517
    DEC R2
    JNZ R2, loop
    OUT R0               ; expose received byte on UO[7:0]
    HALT
