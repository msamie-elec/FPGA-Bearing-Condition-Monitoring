`timescale 1ns/1ps
module tb_bearing_uart_e2e;
 localparam DIV=16; reg clk=0; always #5 clk=~clk;
 reg resetn=0,rx=1;wire tx;
 wire [2:0] led;
 bearing_top #(.DIV(DIV),.TIMEOUT(5000)) dut(.*);
 reg [7:0] weights[0:16383]; reg [31:0] biases[0:511]; reg [80:0] vectors[0:4095];
 integer model,l,n,k,idx,addr,ni,no; reg [31:0] expected;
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
 $display("UART TOP SMOKE PASS");
 $readmemh("build/axi/weights.hex",weights);$readmemh("build/axi/biases.hex",biases);$readmemh("build/axi/vectors.hex",vectors);
 for(model=0;model<4;model=model+1) begin
 exchange(1,8,15,4,0,0,0,0);
 exchange(1,12,15,model==0?0:model==1?3:model==2?5:7,0,0,0,0);
 for(l=0;l<3;l=l+1) begin ni=l==1?16:8;no=l==0?16:l==1?8:2;
 for(n=0;n<no;n=n+1) begin
 for(idx=0;idx<ni;idx=idx+1) begin addr=l*1024+n*32+idx;
 exchange(1,36,15,addr,0,0,0,0);exchange(1,40,1,{24'b0,weights[model*4096+addr]},0,0,0,0);end
 addr=l*32+n;exchange(1,44,15,addr,0,0,0,0);exchange(1,48,15,biases[model*128+addr],0,0,0,0);
 end end
 exchange(2,32,0,0,0,0,0,32'h001a0110);exchange(1,52,15,1,0,0,0,0);
 for(k=model*1024;k<model*1024+16;k=k+1) begin
 expected={15'b0,vectors[k][0],vectors[k][16:1]};
 exchange(3,0,0,vectors[k][48:17],vectors[k][80:49],0,0,expected);
 if({response[11],response[10],response[9],response[8]}===32'b0 || (^ {response[11],response[10],response[9],response[8]})===1'bx) $fatal(1,"invalid cycle count");
 end end
 $display("UART END TO END PASS: 64 vectors, 4 complete models");$finish;end
 initial begin #200000000;$fatal(1,"timeout");end
endmodule
