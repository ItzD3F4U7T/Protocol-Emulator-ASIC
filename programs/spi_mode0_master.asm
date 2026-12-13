; SPI mode-0 controller example.
; UO1=SCK, UO2=MOSI, UO3=CS_N, UI3=MISO.
; CPOL=0, CPHA=0. Sends 0xA5 LSB-first and samples eight MISO Bits into R1.
; After the transfer, R1 is exposed on UIO[7:0] as a simple result mailbox.
    LDI R0, 0xA5
    LDI R1, 0
    LDI R2, 8
    LDI R3, 1
    OUTBIT R3, UO3       ; CS inactive HIGH
    LDI R3, 0
    OUTBIT R3, UO1       ; SCK idle LOW
    OUTBIT R3, UO3       ; assert CS LOW
loop:
    OUTBIT R0, UO2       ; set MOSI before rising edge
    WAIT 4
    LDI R3, 1
    OUTBIT R3, UO1       ; rising edge
    INSHIFT R1, UI3      ; sample MISO
    WAIT 4
    LDI R3, 0
    OUTBIT R3, UO1       ; falling edge
    SHR R0
    DEC R2
    JNZ R2, loop
    LDI R3, 1
    OUTBIT R3, UO3       ; release chip select HIGH
    LDI R2, 0xFF
    OUTIO R1             ; expose received byte on UIO output latch
    DIR R2               ; enable UIO result pins
    HALT
