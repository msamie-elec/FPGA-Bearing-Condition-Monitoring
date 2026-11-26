# OOC synthesis smoke test, or implementation of an existing integrated project.
# Never programs hardware and never produces a bitstream.
set action [lindex $argv 0]
set root [file normalize [lindex $argv 1]]
if {$action eq "synth"} {
    create_project -in_memory -part xc7a35ticsg324-1L
    foreach name {npu_weight_bank npu_scalable_core npu_accelerator_ip} {
        read_verilog -sv [file join $root ip neural_accelerator rtl ${name}.sv]
    }
    synth_design -top npu_accelerator_ip -part xc7a35ticsg324-1L -mode out_of_context
    create_clock -name clk -period 10.000 [get_ports clk]
    report_utilization -file utilization.rpt
    report_timing_summary -report_unconstrained -file timing.rpt
    report_drc -file drc.rpt
    write_checkpoint -force npu_ooc.dcp
    puts "OOC SYNTHESIS ONLY: not board timing closure or AXI integration"
} elseif {$action eq "implement"} {
    open_project [lindex $argv 2]
    if {[llength [get_files -of_objects [get_filesets constrs_1] -filter {FILE_TYPE == XDC}]] == 0} {
        error "Implementation requires reviewed board and timing constraints"
    }
    launch_runs synth_1 -jobs 4
    wait_on_run synth_1
    if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis failed"}
    launch_runs impl_1 -to_step route_design -jobs 4
    wait_on_run impl_1
    if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Implementation failed"}
    open_run impl_1
    report_timing_summary -delay_type min_max -report_unconstrained -file timing.rpt
    report_drc -file drc.rpt
    report_cdc -file cdc.rpt
    check_timing -verbose -file check_timing.rpt
    report_utilization -file utilization.rpt
    puts "ROUTING COMPLETE: independent timing/DRC/CDC review still required"
} else {
    error "Unknown action"
}
exit
