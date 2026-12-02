`timescale 1ns/1ps
module bearing_top #(parameter DIV=868, TIMEOUT=10000000)(input wire clk,resetn,rx,output wire tx, output wire [2:0] led);
 // Both assertion and release are synchronous in the internal clock domain.
 (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] reset_pipe = 2'b00;
 reg reset_distributed = 1'b0;
 always @(posedge clk) begin
   reset_pipe <= {reset_pipe[0], resetn};
   reset_distributed <= reset_pipe[1];
 end
 wire rstn=reset_distributed;
 wire [7:0] rx_data,tx_data; wire rx_valid,rx_error,tx_valid,tx_ready;
 wire [7:0] awaddr;
 wire awvalid;
 wire awready;
 wire [31:0] wdata;
 wire [3:0] wstrb;
 wire wvalid;
 wire wready;
 wire [1:0] bresp;
 wire bvalid;
 wire bready;
 wire [7:0] araddr;
 wire arvalid;
 wire arready;
 wire [31:0] rdata;
 wire [1:0] rresp;
 wire rvalid;
 wire rready;
 wire [31:0] in_data;
 wire in_valid;
 wire in_ready;
 wire in_last;
 wire [31:0] out_data;
 wire out_valid;
 wire out_ready;
 wire out_last;
 wire model_ready, transaction_ok;
 reg [24:0] activity = 0;
 always @(posedge clk) begin
   if (!rstn) activity <= 0;
   else if (transaction_ok) activity <= 25'd20000000;
   else if (activity != 0) activity <= activity - 1'b1;
 end
 assign led = {activity != 0, model_ready, rstn};
 bearing_uart_phy #(.DIV(DIV)) phy(.clk(clk),.resetn(rstn),.rx(rx),.tx(tx),.rx_data(rx_data),.rx_valid(rx_valid),.rx_error(rx_error),.tx_data(tx_data),.tx_valid(tx_valid),.tx_ready(tx_ready));
 bearing_uart_bridge #(.TIMEOUT(TIMEOUT)) bridge(.clk(clk),.resetn(rstn),.rx_data(rx_data),.rx_valid(rx_valid),.rx_error(rx_error),.tx_data(tx_data),.tx_valid(tx_valid),.tx_ready(tx_ready),.awaddr(awaddr),.awvalid(awvalid),.awready(awready),.wdata(wdata),.wstrb(wstrb),.wvalid(wvalid),.wready(wready),.bresp(bresp),.bvalid(bvalid),.bready(bready),.araddr(araddr),.arvalid(arvalid),.arready(arready),.rdata(rdata),.rresp(rresp),.rvalid(rvalid),.rready(rready),.in_data(in_data),.in_valid(in_valid),.in_ready(in_ready),.in_last(in_last),.out_data(out_data),.out_valid(out_valid),.out_ready(out_ready),.out_last(out_last),.transaction_ok(transaction_ok));
 bearing_axi_npu npu(.aclk(clk),.aresetn(rstn),.s_axi_awaddr(awaddr),.s_axi_awvalid(awvalid),.s_axi_awready(awready),.s_axi_wdata(wdata),.s_axi_wstrb(wstrb),.s_axi_wvalid(wvalid),.s_axi_wready(wready),.s_axi_bresp(bresp),.s_axi_bvalid(bvalid),.s_axi_bready(bready),.s_axi_araddr(araddr),.s_axi_arvalid(arvalid),.s_axi_arready(arready),.s_axi_rdata(rdata),.s_axi_rresp(rresp),.s_axi_rvalid(rvalid),.s_axi_rready(rready),.s_axis_tdata(in_data),.s_axis_tvalid(in_valid),.s_axis_tready(in_ready),.s_axis_tlast(in_last),.m_axis_tdata(out_data),.m_axis_tvalid(out_valid),.m_axis_tready(out_ready),.m_axis_tlast(out_last),.model_ready(model_ready));
endmodule
