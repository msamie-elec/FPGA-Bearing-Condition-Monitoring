`timescale 1ns/1ps
module bearing_uart_phy #(parameter DIV=868)(input wire clk,resetn,rx,output wire tx,output reg [7:0] rx_data,output reg rx_valid,rx_error,input wire [7:0] tx_data,input wire tx_valid,output wire tx_ready);
 (* ASYNC_REG="TRUE" *) reg sync1,sync2;
 reg [31:0] rc,tc; reg [3:0] ri,ti; reg [7:0] rshift;reg [9:0] tshift;reg rb,tb;
 assign tx=tb?tshift[0]:1'b1;assign tx_ready=!tb;
 always @(posedge clk) begin
 if(!resetn) begin sync1<=1;sync2<=1;rc<=0;tc<=0;ri<=0;ti<=0;rshift<=0;tshift<=10'h3ff;rb<=0;tb<=0;rx_data<=0;rx_valid<=0;rx_error<=0;end
 else begin sync1<=rx;sync2<=sync1;rx_valid<=0;rx_error<=0;
 if(!rb) begin if(!sync2) begin rb<=1;ri<=0;rc<=DIV/2-1;end end
 else if(rc!=0) rc<=rc-1;else begin rc<=DIV-1;
 if(ri==0) begin if(sync2) begin rb<=0;rx_error<=1;end else ri<=1;end
 else if(ri<=8) begin rshift[ri-1]<=sync2;ri<=ri+1;end
 else begin rb<=0;if(sync2) begin rx_data<=rshift;rx_valid<=1;end else rx_error<=1;end end
 if(!tb) begin if(tx_valid) begin tshift<={1'b1,tx_data,1'b0};tb<=1;ti<=0;tc<=DIV-1;end end
 else if(tc!=0) tc<=tc-1;else begin tc<=DIV-1;if(ti==9) tb<=0;else begin ti<=ti+1;tshift<={1'b1,tshift[9:1]};end end
 end end
endmodule
