set root [file normalize [file join [file dirname [info script]] ..]]
source [file join $root vivado create_bearing_project.tcl]
launch_runs synth_1 -jobs 4
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis incomplete"}
launch_runs impl_1 -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Implementation incomplete"}
open_run impl_1
set out [file join $root build reports]
file mkdir $out
report_timing_summary -file [file join $out timing.rpt]
report_utilization -file [file join $out utilization.rpt]
report_drc -file [file join $out drc.rpt]
report_power -file [file join $out power_estimate.rpt]

source [file join $root vivado report_signoff.tcl]
