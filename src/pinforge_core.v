/*
 * PinForge v0.1 microcoded protocol engine.
 * 64 x 16-bit program store; four 8-bit registers; 6-bit program counter.
 * One instruction is issued per clk except WAIT/WAITPIN stalls.
 * WAIT n inserts exactly n additional clk cycles before the next instruction.
 * Program memory is intentionally not reset: load it through the host port.
 */
`default_nettype none

module pinforge_core (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        prog_we,
    input  wire [5:0]  prog_addr,
    input  wire [15:0] prog_data,
    input  wire        start_pulse,
    input  wire        stop_pulse,
    input  wire        host_hold,
    input  wire [7:0]  ui_in,
    input  wire [7:0]  uio_in,
    output reg  [7:0]  out_pins,
    output reg  [7:0]  uio_out,
    output reg  [7:0]  uio_oe,
    output reg         running,
    output reg         fault
);
    localparam [3:0] OP_NOP      = 4'h0;
    localparam [3:0] OP_LDI      = 4'h1;
    localparam [3:0] OP_OUT      = 4'h2;
    localparam [3:0] OP_DIR      = 4'h3;
    localparam [3:0] OP_IN       = 4'h4;
    localparam [3:0] OP_WAIT     = 4'h5;
    localparam [3:0] OP_SHL      = 4'h6;
    localparam [3:0] OP_SHR      = 4'h7;
    localparam [3:0] OP_JMP      = 4'h8;
    localparam [3:0] OP_JNZ      = 4'h9;
    localparam [3:0] OP_OUTBIT   = 4'hA;
    localparam [3:0] OP_INSHIFT  = 4'hB;
    localparam [3:0] OP_WAITPIN  = 4'hC;
    localparam [3:0] OP_DEC      = 4'hD;
    localparam [3:0] OP_OUTIO    = 4'hE;
    localparam [3:0] OP_HALT     = 4'hF;

    reg [15:0] program_mem [0:63];
    reg [7:0] regs [0:3];
    reg [5:0] pc;
    reg wait_active;
    reg [11:0] wait_count;
    wire [15:0] instruction = program_mem[pc];
    wire [3:0] opcode = instruction[15:12];
    wire [1:0] rd = instruction[11:10];
    wire [7:0] selected_input = instruction[9] ? uio_in : ui_in;
    wire selected_pin = selected_input[instruction[8:6]];
    // Single write port; no reset is applied to the program store.
    always @(posedge clk) begin
        if (prog_we)
            program_mem[prog_addr] <= prog_data;
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            pc          <= 6'b0;
            regs[0]     <= 8'b0;
            regs[1]     <= 8'b0;
            regs[2]     <= 8'b0;
            regs[3]     <= 8'b0;
            out_pins    <= 8'b0;
            uio_out     <= 8'b0;
            uio_oe      <= 8'b0;
            running     <= 1'b0;
            fault       <= 1'b0;
            wait_active <= 1'b0;
            wait_count  <= 12'b0;
        end else if (stop_pulse) begin
            // Stop in a benign electrical state: dedicated outputs LOW and
            // all bidirectional pads released (input/high impedance).
            running     <= 1'b0;
            out_pins    <= 8'b0;
            uio_out     <= 8'b0;
            uio_oe      <= 8'b0;
            wait_active <= 1'b0;
            wait_count  <= 12'b0;
        end else if (start_pulse) begin
            pc          <= 6'b0;
            regs[0]     <= 8'b0;
            regs[1]     <= 8'b0;
            regs[2]     <= 8'b0;
            regs[3]     <= 8'b0;
            out_pins    <= 8'b0;
            uio_out     <= 8'b0;
            uio_oe      <= 8'b0;
            running     <= 1'b1;
            fault       <= 1'b0;
            wait_active <= 1'b0;
            wait_count  <= 12'b0;
        end else if (host_hold) begin
            // Freeze execution while the host owns the shared SPI pins.
        end else if (running) begin
            if (wait_active) begin
                if (wait_count <= 12'd1) begin
                    wait_count  <= 12'b0;
                    wait_active <= 1'b0;
                end else begin
                    wait_count <= wait_count - 1'b1;
                end
            end else begin
                pc <= pc + 1'b1;
                case (opcode)
                    OP_NOP: begin
                        // No operation.
                    end
                    OP_LDI: begin
                        regs[rd] <= instruction[7:0];
                    end
                    OP_OUT: begin
                        out_pins <= regs[rd];
                    end
                    OP_DIR: begin
                        // uio_oe is active-high: 1 drives, 0 releases/input.
                        uio_oe <= regs[rd];
                    end
                    OP_IN: begin
                        regs[rd] <= instruction[0] ? uio_in : ui_in;
                    end
                    OP_WAIT: begin
                        wait_active <= 1'b1;
                        if (instruction[11:0] == 12'b0)
                            wait_count <= 12'd1;
                        else
                            wait_count <= instruction[11:0];
                    end
                    OP_SHL: begin
                        regs[rd] <= {regs[rd][6:0], 1'b0};
                    end
                    OP_SHR: begin
                        regs[rd] <= {1'b0, regs[rd][7:1]};
                    end
                    OP_JMP: begin
                        pc <= instruction[5:0];
                    end
                    OP_JNZ: begin
                        if (regs[rd] != 8'b0)
                            pc <= instruction[5:0];
                    end
                    OP_OUTBIT: begin
                        out_pins[instruction[9:7]] <= regs[rd][0];
                    end
                    OP_INSHIFT: begin
                        // Bit 5 selects shift direction: 0=left/append (MSB-first),
                        // 1=right/insert at MSB (LSB-first, useful for UART).
                        if (instruction[5])
                            regs[rd] <= {selected_pin, regs[rd][7:1]};
                        else
                            regs[rd] <= {regs[rd][6:0], selected_pin};
                    end
                    OP_WAITPIN: begin
                        if (selected_pin != instruction[5])
                            pc <= pc;
                    end
                    OP_DEC: begin
                        regs[rd] <= regs[rd] - 1'b1;
                    end
                    OP_OUTIO: begin
                        // Set data separately from direction; open-drain is
                        // implemented by writing 0 and toggling uio_oe.
                        uio_out <= regs[rd];
                    end
                    OP_HALT: begin
                        running     <= 1'b0;
                        wait_active <= 1'b0;
                    end
                    default: begin
                        running <= 1'b0;
                        fault   <= 1'b1;
                    end
                endcase
            end
        end
    end
endmodule

`default_nettype wire
