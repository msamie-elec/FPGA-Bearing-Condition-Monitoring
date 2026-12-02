set root [file normalize [file join [file dirname [info script]] ..]]
set project_dir [file join $root build integrated]
if {[file exists $project_dir]} {
 if {[llength [get_projects -quiet]] != 0} {error "Close the open project before rebuilding"}
 set backup "${project_dir}_previous_[clock seconds]"
 if {[file exists $backup]} {error "Backup already exists: $backup"}
 file rename $project_dir $backup
 puts "Previous generated project archived at $backup"
}
create_project bearing $project_dir -part xc7a35ticsg324-1L
foreach dir {ip/neural_accelerator/rtl rtl/axi rtl/integration rtl/top} {
 add_files [glob -directory [file join $root $dir] *.sv]
}
add_files -fileset constrs_1 [file join $root constraints arty_a7.xdc]
set_property verilog_define {FBCM_DSP48E1} [get_filesets sources_1]
set_property top bearing_top [current_fileset]
add_files -fileset sim_1 [file join $root tb tb_bearing_uart_top.sv]
set_property top tb_bearing_uart_top [get_filesets sim_1]
set_property AUTO_INCREMENTAL_CHECKPOINT 0 [get_runs synth_1]
update_compile_order -fileset sources_1
