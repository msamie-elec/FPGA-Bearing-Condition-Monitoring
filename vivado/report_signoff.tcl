# Source with a routed design open. Does not change constraints or program hardware.
set root [file normalize [file join [file dirname [info script]] ..]]
set out [file join $root build signoff]
file mkdir $out
set f [open [file join $out identity.txt] w]
foreach p {PART BOARD_PART} {puts $f "$p: [get_property $p [current_project]]"}
foreach p {CFGBVS CONFIG_VOLTAGE} {puts $f "$p: [get_property $p [current_design]]"}
puts $f "Vivado: [version -short]"
puts $f "Run: [get_property STATUS [get_runs impl_1]]"
close $f
report_timing_summary -delay_type min_max -report_unconstrained -file [file join $out timing.rpt]
check_timing -verbose -file [file join $out check_timing.rpt]
report_route_status -file [file join $out route_status.rpt]
report_drc -file [file join $out drc.rpt]
report_methodology -file [file join $out methodology.rpt]
report_cdc -file [file join $out cdc.rpt]
report_utilization -hierarchical -file [file join $out utilization.rpt]
report_power -file [file join $out power.rpt]
report_timing -max_paths 50 -file [file join $out critical_paths.rpt]
report_exceptions -file [file join $out exceptions.rpt]
puts "Reports saved to $out; review before bitstream generation."
# Inspect actual primitive register mapping, rather than assume RTL inference.
set f [open [file join $out dsp_pipeline.txt] w]
foreach c [get_cells -hier -filter {REF_NAME == DSP48E1}] {
    puts $f "[get_property NAME $c]"
    foreach p {AREG BREG MREG PREG} {puts $f "  $p = [get_property $p $c]"}
}
close $f
set dsps [get_cells -hier -filter {REF_NAME == DSP48E1}]
set mapped 0
foreach c $dsps {
    if {[get_property MREG $c] == 1 && [get_property PREG $c] == 1} {incr mapped}
}
puts "DSP mapping: $mapped of [llength $dsps] have MREG=1 and PREG=1 (target 8 of 8)"
if {[llength $dsps] != 8 || $mapped != 8} {puts "REVIEW REQUIRED: DSP mapping target not met"}
