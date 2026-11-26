# Run in Vivado Tcl console after opening implemented design.
set out [file join [get_property DIRECTORY [current_project]] .. reports]
file mkdir $out
report_utilization -hierarchical -file [file join $out hierarchical_utilization.rpt]
report_timing -max_paths 50 -file [file join $out critical_paths.rpt]
report_high_fanout_nets -max_nets 50 -file [file join $out high_fanout.rpt]
report_methodology -file [file join $out methodology.rpt]
