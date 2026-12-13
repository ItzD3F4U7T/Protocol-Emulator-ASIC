/*
 * Copyright (c) 2026 PinForge contributors
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none

module tt_um_itzd3f4u7t_pinforge (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    wire prog_we;
    wire [5:0] prog_addr;
    wire [15:0] prog_data;
    wire start_pulse, stop_pulse, host_selected;
    wire [7:0] core_out, core_uio_out, core_uio_oe;
    wire core_running, core_fault;
    wire [7:0] core_ui_in, core_uio_in;

    // Two-flop synchronizers on protocol inputs. The host loader has its own
    // synchronizers because its SPI pins are sampled independently.
    reg [7:0] ui_meta, ui_sync;
    reg [7:0] uio_meta, uio_sync;

    always @(posedge clk) begin
        if (!rst_n) begin
            ui_meta  <= 8'b0;
            ui_sync  <= 8'b0;
            uio_meta <= 8'b0;
            uio_sync <= 8'b0;
        end else begin
            ui_meta  <= ui_in;
            ui_sync  <= ui_meta;
            uio_meta <= uio_in;
            uio_sync <= uio_meta;
        end
    end

    assign core_ui_in = ui_sync;
    assign core_uio_in = uio_sync;

    pinforge_host host (
        .clk(clk), .rst_n(rst_n), .ui_in(ui_in), .uio_in(uio_in),
        .prog_we(prog_we), .prog_addr(prog_addr), .prog_data(prog_data),
        .start_pulse(start_pulse), .stop_pulse(stop_pulse),
        .host_selected(host_selected)
    );

    pinforge_core core (
        .clk(clk), .rst_n(rst_n),
        .prog_we(prog_we), .prog_addr(prog_addr), .prog_data(prog_data),
        .start_pulse(start_pulse), .stop_pulse(stop_pulse),
        .host_hold(host_selected),
        .ui_in(core_ui_in), .uio_in(core_uio_in),
        .out_pins(core_out), .uio_out(core_uio_out), .uio_oe(core_uio_oe),
        .running(core_running), .fault(core_fault)
    );

    // During host selection, uo[0] is the one-bit MISO/status output.
    assign uo_out = host_selected ? {core_out[7:1], core_running} : core_out;
    assign uio_out = core_uio_out;
    assign uio_oe = host_selected ? 8'b0 : core_uio_oe;

    wire _unused = &{ena, core_fault, 1'b0};
endmodule

`default_nettype wire
