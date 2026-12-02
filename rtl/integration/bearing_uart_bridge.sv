`timescale 1ns/1ps
// Byte-level UART protocol engine. One outstanding request.
module bearing_uart_bridge #(parameter TIMEOUT=10000000)(
 input wire clk, resetn, input wire [7:0] rx_data, input wire rx_valid, rx_error,
 output wire [7:0] tx_data, output wire tx_valid, input wire tx_ready,
 output reg [7:0] awaddr, output reg awvalid, input wire awready,
 output reg [31:0] wdata, output reg [3:0] wstrb, output reg wvalid, input wire wready,
 input wire [1:0] bresp, input wire bvalid, output wire bready,
 output reg [7:0] araddr, output reg arvalid, input wire arready,
 input wire [31:0] rdata, input wire [1:0] rresp, input wire rvalid, output wire rready,
 output reg [31:0] in_data, output reg in_valid, in_last, input wire in_ready,
 input wire [31:0] out_data, input wire out_valid,out_last, output wire out_ready, output wire transaction_ok);
 localparam RX=0, EXEC=1, WR=2, RD=3, SEND0=4,SEND1=5,GET0=6,GET1=7,TX=8;
 reg [3:0] state; reg [3:0] idx; reg [31:0] timer;
 reg [7:0] cmd,addr,strobe,check,status; reg [31:0] a,b,ra,rb;
 reg [7:0] txbyte;
 assign transaction_ok = state==TX && tx_ready && idx==12 && status==0;
 assign tx_data=txbyte; assign tx_valid=state==TX;
 assign bready=state==WR; assign rready=state==RD; assign out_ready=state==GET0||state==GET1;
 always @* begin
 case(idx)
 0:txbyte=8'h5a;1:txbyte=cmd;2:txbyte=status;3:txbyte=0;
 4:txbyte=ra[7:0];5:txbyte=ra[15:8];6:txbyte=ra[23:16];7:txbyte=ra[31:24];
 8:txbyte=rb[7:0];9:txbyte=rb[15:8];10:txbyte=rb[23:16];11:txbyte=rb[31:24];
 default:txbyte=cmd^status^ra[7:0]^ra[15:8]^ra[23:16]^ra[31:24]^rb[7:0]^rb[15:8]^rb[23:16]^rb[31:24]; endcase end
 task automatic reply(input [7:0] s,input [31:0] x,y); begin status<=s;ra<=x;rb<=y;idx<=0;state<=TX;end endtask
 always @(posedge clk) begin
 if(!resetn) begin state<=RX;idx<=0;timer<=0;cmd<=0;addr<=0;strobe<=0;check<=0;a<=0;b<=0;ra<=0;rb<=0;status<=0;awaddr<=0;awvalid<=0;wdata<=0;wstrb<=0;wvalid<=0;araddr<=0;arvalid<=0;in_data<=0;in_valid<=0;in_last<=0;end
 else case(state)
 RX: begin
 if(rx_error) begin if(idx!=0) reply(5,0,0); else idx<=0; end
 else if(rx_valid) begin timer<=0;
 if(idx==0) begin if(rx_data==8'ha5) begin idx<=1;check<=0;cmd<=0;end end
 else if(idx==12) begin if(rx_data!=check) reply(1,0,0);else state<=EXEC;end
 else begin check<=check^rx_data;idx<=idx+1'b1;
 case(idx) 1:cmd<=rx_data;2:addr<=rx_data;3:strobe<=rx_data;
 4,5,6,7:a[(idx-4)*8+:8]<=rx_data;
 8,9,10,11:b[(idx-8)*8+:8]<=rx_data;endcase end end
 else if(idx!=0) begin if(timer>=TIMEOUT-1) reply(5,0,0);else timer<=timer+1;end end
 EXEC:case(cmd)
 1:begin awaddr<=addr;awvalid<=1;wdata<=a;wstrb<=strobe[3:0];wvalid<=1;state<=WR;end
 2:begin araddr<=addr;arvalid<=1;state<=RD;end
 3:begin in_data<=a;in_valid<=1;in_last<=0;state<=SEND0;end
 4:reply(0,32'h42434d31,0);default:reply(2,0,0);endcase
 WR:begin if(awready) awvalid<=0;if(wready) wvalid<=0;if(bvalid) reply(bresp==0?0:3,0,0);end
 RD:begin if(arready) arvalid<=0;if(rvalid) reply(rresp==0?0:3,rdata,0);end
 SEND0:if(in_ready) begin in_data<=b;in_last<=1;state<=SEND1;end
 SEND1:if(in_ready) begin in_valid<=0;state<=GET0;end
 GET0:if(out_valid) begin ra<=out_data;state<=GET1;end
 GET1:if(out_valid) reply((ra[31:24]!=0||!out_last)?4:0,ra,out_data);
 TX:if(tx_ready) begin if(idx==12) begin idx<=0;timer<=0;state<=RX;end else idx<=idx+1'b1;end
 default:state<=RX;endcase end
endmodule
