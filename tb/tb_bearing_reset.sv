`timescale 1ns/1ps
module tb_bearing_reset;
 reg clk=0, resetn=0, rx=1;
 wire tx;
 always #5 clk=~clk;
 wire [2:0] led;
 bearing_top #(.DIV(16),.TIMEOUT(5000)) dut(.*);
 task check_reset(input expected);
 begin
   repeat(2) begin @(posedge clk); #1;
     if(dut.rstn !== !expected) $fatal(1,"early reset transition");
   end
   @(posedge clk); #1;
   if(dut.rstn !== expected) $fatal(1,"missing reset transition");
 end endtask
 initial begin
   repeat(5) @(negedge clk);
   #2; resetn=1; check_reset(1);
   repeat(5) @(negedge clk);
   #2; resetn=0; #1;
   if(dut.rstn !== 1) $fatal(1,"asynchronous assertion");
   check_reset(0);
   @(posedge clk); #1;
   if(tx !== 1 || dut.awvalid !== 0 || dut.in_valid !== 0) $fatal(1,"reset idle state");
   @(negedge clk); #2; resetn=1; check_reset(1);
   $display("BEARING RESET PASS"); $finish;
 end
 initial begin #10000; $fatal(1,"timeout"); end
endmodule
