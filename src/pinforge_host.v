/*
 * PinForge serial program loader.
 * Host interface: SPI mode 0, MSB first, active-low CS.
 * ui_in[0] = CS_N, uio_in[0] = SCK, uio_in[1] = MOSI.
 * The top level forces all uio output enables low while CS is asserted.
 * A frame is 32 bits: command[7:0], address[7:0], instruction[15:0].
 * Commands: A5 = write one instruction; 5A = start at address 0;
 *           3C = stop execution. Address must be 0..63.
 * SCK is synchronized to clk; keep host SCK well below clk/4.
 */
`default_nettype none

module pinforge_host (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [7:0]  ui_in,
    input  wire [7:0]  uio_in,
    output reg         prog_we,
    output reg  [5:0]  prog_addr,
    output reg  [15:0] prog_data,
    output reg         start_pulse,
    output reg         stop_pulse,
    output wire        host_selected
);
    reg cs_meta, cs_sync;
    reg sck_meta, sck_sync, sck_prev;
    reg mosi_meta, mosi_sync;
    reg [31:0] shift_reg;
    reg [5:0] bit_count;
    wire [31:0] next_frame = {shift_reg[30:0], mosi_sync};

    assign host_selected = ~cs_sync;

    always @(posedge clk) begin
        if (!rst_n) begin
            cs_meta       <= 1'b1;
            cs_sync       <= 1'b1;
            sck_meta      <= 1'b0;
            sck_sync      <= 1'b0;
            sck_prev      <= 1'b0;
            mosi_meta     <= 1'b0;
            mosi_sync     <= 1'b0;
            shift_reg     <= 32'b0;
            bit_count     <= 6'b0;
            prog_we       <= 1'b0;
            prog_addr     <= 6'b0;
            prog_data     <= 16'b0;
            start_pulse   <= 1'b0;
            stop_pulse    <= 1'b0;
        end else begin
            // Two-flop synchronizers for host control/data signals.
            cs_meta   <= ui_in[0];
            cs_sync   <= cs_meta;
            sck_meta  <= uio_in[0];
            sck_sync  <= sck_meta;
            mosi_meta <= uio_in[1];
            mosi_sync <= mosi_meta;
            sck_prev  <= sck_sync;

            // Commands are one-cycle pulses in the clk domain.
            prog_we     <= 1'b0;
            start_pulse <= 1'b0;
            stop_pulse  <= 1'b0;

            if (cs_sync) begin
                bit_count <= 6'b0;
                shift_reg <= 32'b0;
            end else if (sck_sync && !sck_prev) begin
                shift_reg <= next_frame;
                if (bit_count == 6'd31) begin
                    bit_count <= 6'b0;
                    case (next_frame[31:24])
                        8'hA5: begin
                            prog_addr <= next_frame[21:16];
                            prog_data <= next_frame[15:0];
                            if (next_frame[23:22] == 2'b00)
                                prog_we <= 1'b1;
                        end
                        8'h5A: start_pulse <= 1'b1;
                        8'h3C: stop_pulse  <= 1'b1;
                        default: begin
                            // Unknown command: ignore the complete frame.
                        end
                    endcase
                end else begin
                    bit_count <= bit_count + 1'b1;
                end
            end
        end
    end
endmodule

`default_nettype wire
