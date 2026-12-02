`timescale 1ns/1ps
module tb_bearing_uart_top;
 localparam DIV=16; reg clk=0; always #5 clk=~clk;
 reg resetn=0,rx=1;wire tx;
 wire [2:0] led;
 bearing_top #(.DIV(DIV),.TIMEOUT(5000)) dut(.*);
 reg [7:0] response[0:12]; reg [7:0] chk;integer i;
 task send(input [7:0] v);integer j;begin @(negedge clk);rx=0;repeat(DIV) @(negedge clk);for(j=0;j<8;j=j+1)begin rx=v[j];repeat(DIV) @(negedge clk);end rx=1;repeat(DIV) @(negedge clk);end endtask
 task receive(output reg [7:0] v);integer j;begin @(negedge tx);repeat(DIV+DIV/2) @(negedge clk);for(j=0;j<8;j=j+1)begin v[j]=tx;repeat(DIV) @(negedge clk);end if(tx!==1) $fatal(1,"stop bit");end endtask
 task exchange(input [7:0] cmd,addr,strobe,input [31:0] a,b,input corrupt,input [7:0] status,input [31:0] expected);integer j;reg [7:0] sum;begin
 fork
 begin sum=cmd^addr^strobe;send(8'ha5);send(cmd);send(addr);send(strobe);for(j=0;j<4;j=j+1)begin send(a[j*8+:8]);sum=sum^a[j*8+:8];end for(j=0;j<4;j=j+1)begin send(b[j*8+:8]);sum=sum^b[j*8+:8];end send(sum^{7'b0,corrupt});end
 begin for(i=0;i<13;i=i+1)receive(response[i]);end
 join
 chk=0;for(i=1;i<12;i=i+1)chk=chk^response[i];
 if(response[0]!==8'h5a||response[1]!==cmd||response[2]!==status||response[3]!==0||response[12]!==chk||{response[7],response[6],response[5],response[4]}!==expected) $fatal(1,"bad response cmd=%h status=%h data=%h",cmd,response[2],{response[7],response[6],response[5],response[4]});
 repeat(DIV*2) @(negedge clk);end endtask
 initial begin repeat(10) @(negedge clk);resetn=1;repeat(10) @(negedge clk);
 exchange(4,0,0,0,0,0,0,32'h42434d31);
 exchange(2,0,0,0,0,0,0,32'h42434d31);
 exchange(1,8'h10,15,32'h12345678,0,0,0,0);
 exchange(1,8'h10,15,32'hffffffff,0,1,1,0);
 exchange(2,8'h10,0,0,0,0,0,32'h12345678);
 exchange(1,0,15,0,0,0,3,0);
 exchange(3,0,0,0,0,0,4,32'h01000000);
 exchange(8'h99,0,0,0,0,0,2,0);
 $display("UART TOP SMOKE PASS");$finish;end
 initial begin #10000000;$fatal(1,"timeout");end
endmodule
