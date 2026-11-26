set root [file normalize [file join [file dirname [info script]] ..]]
create_project bearing [file join $root build integrated] -part xc7a35ticsg324-1L
foreach dir {ip/neural_accelerator/rtl rtl/axi rtl/integration rtl/top} {
 add_files [glob -directory [file join $root $dir] *.sv]
}
add_files -fileset constrs_1 [file join $root constraints arty_a7.xdc]
set_property top bearing_top [current_fileset]
add_files -fileset sim_1 [file join $root tb tb_bearing_uart_top.sv]
set_property top tb_bearing_uart_top [get_filesets sim_1]
update_compile_order -fileset sources_1
