# PinForge testbench

This testbench uses Cocotb and Icarus Verilog. Install the Python requirements with:

```sh
python -m pip install -r requirements.txt
```

Run RTL tests:

```sh
make clean
make
python -m cocotb_tools.check_results results.xml
```

The testbench loads programs using the same 32-bit SPI command frames as the hardware. For gate-level simulation, first run the Tiny Tapeout GDS flow and use its generated gate-level netlist as `gate_level_netlist.v`, then run `make GATES=yes` with `PDK_ROOT` configured.
