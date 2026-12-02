set_property -dict {PACKAGE_PIN E3 IOSTANDARD LVCMOS33} [get_ports clk]
create_clock -period 10.000 [get_ports clk]
set_property -dict {PACKAGE_PIN C2 IOSTANDARD LVCMOS33} [get_ports resetn]
set_property -dict {PACKAGE_PIN A9 IOSTANDARD LVCMOS33} [get_ports rx]
set_property -dict {PACKAGE_PIN D10 IOSTANDARD LVCMOS33} [get_ports tx]

set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]

set_property -dict {PACKAGE_PIN H5 IOSTANDARD LVCMOS33} [get_ports {led[0]}]
set_property -dict {PACKAGE_PIN J5 IOSTANDARD LVCMOS33} [get_ports {led[1]}]
set_property -dict {PACKAGE_PIN T9 IOSTANDARD LVCMOS33} [get_ports {led[2]}]

# FBCM_20 late sign-off refinement: external asynchronous signals.
# The register D pins below were confirmed in the implemented netlist.
# The first-stage external path alone is excluded; FF1->FF2 remains timed.
# Do not substitute blanket set_false_path -from [get_ports rx/resetn].
set_false_path -from [get_ports resetn] \
    -to [get_pins {reset_pipe_reg[0]/D}]
set_false_path -from [get_ports rx] \
    -to [get_pins {phy/sync1_reg/D}]
