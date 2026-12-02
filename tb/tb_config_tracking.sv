`timescale 1ns/1ps
module tb_config_tracking;
reg  aclk=0;
reg  aresetn=0;
reg [7:0] s_axi_awaddr=0;
reg  s_axi_awvalid=0;
wire  s_axi_awready;
reg [31:0] s_axi_wdata=0;
reg [3:0] s_axi_wstrb=0;
reg  s_axi_wvalid=0;
wire  s_axi_wready;
wire [1:0] s_axi_bresp;
wire  s_axi_bvalid;
reg  s_axi_bready=0;
reg [7:0] s_axi_araddr=0;
reg  s_axi_arvalid=0;
wire  s_axi_arready;
wire [31:0] s_axi_rdata;
wire [1:0] s_axi_rresp;
wire  s_axi_rvalid;
reg  s_axi_rready=0;
reg [31:0] s_axis_tdata=0;
reg  s_axis_tvalid=0;
wire  s_axis_tready;
reg  s_axis_tlast=0;
wire [31:0] m_axis_tdata;
wire  m_axis_tvalid;
reg  m_axis_tready=0;
wire  m_axis_tlast;
always #5 aclk=~aclk;
wire model_ready;
 bearing_axi_npu dut(.*);
reg [7:0] weights[0:16383]; reg [31:0] biases[0:511]; reg [80:0] vectors[0:4095];
integer model,l,n,i,k,addr,ni,no; reg [31:0] expected;
task automatic aw_send(input [7:0] a); begin @(negedge aclk);s_axi_awaddr=a;s_axi_awvalid=1;do @(posedge aclk);while(!s_axi_awready);@(negedge aclk);s_axi_awvalid=0;end endtask
task automatic w_send(input [31:0] d,input [3:0] st);begin @(negedge aclk);s_axi_wdata=d;s_axi_wstrb=st;s_axi_wvalid=1;do @(posedge aclk);while(!s_axi_wready);@(negedge aclk);s_axi_wvalid=0;end endtask
task automatic wr(input [7:0] a,input [31:0] d,input [3:0] st,input [1:0] resp);begin
 if(a[2]) begin aw_send(a);w_send(d,st);end else begin w_send(d,st);aw_send(a);end
 wait(s_axi_bvalid);repeat(2) begin @(negedge aclk);if(!s_axi_bvalid||s_axi_bresp!==resp)$fatal(1,"write %h response %h expected %h",a,s_axi_bresp,resp);end
 s_axi_bready=1;@(negedge aclk);s_axi_bready=0;end endtask
task automatic rd(input [7:0] a,input [31:0] d);begin @(negedge aclk);s_axi_araddr=a;s_axi_arvalid=1;do @(posedge aclk);while(!s_axi_arready);@(negedge aclk);s_axi_arvalid=0;wait(s_axi_rvalid);repeat(2)begin @(negedge aclk);if(!s_axi_rvalid||s_axi_rresp!==0||s_axi_rdata!==d)$fatal(1,"read %h got %h expected %h",a,s_axi_rdata,d);end s_axi_rready=1;@(negedge aclk);s_axi_rready=0;end endtask
task automatic beat(input [31:0] d,input last);begin @(negedge aclk);s_axis_tdata=d;s_axis_tlast=last;s_axis_tvalid=1;do @(posedge aclk);while(!s_axis_tready);@(negedge aclk);s_axis_tvalid=0;end endtask
task automatic receive(input [31:0] d,input last,input check_data);reg [31:0] held;begin wait(m_axis_tvalid);held=m_axis_tdata;repeat(3)begin @(negedge aclk);if(!m_axis_tvalid||m_axis_tlast!==last||m_axis_tdata!==held||(check_data&&held!==d))$fatal(1,"stream got %h expected %h",held,d);end m_axis_tready=1;@(negedge aclk);m_axis_tready=0;end endtask
initial begin
 repeat(4) @(negedge aclk);aresetn=1;
 wr(8,4,15,0);wr(64,32'h00000202,15,0);wr(68,32'h00000100,15,0);
 wr(36,2,15,0);wr(40,7,1,2); // invalid column
 wr(36,32,15,0);wr(40,3,1,0);wr(40,4,1,0);
 wr(36,0,15,0);wr(40,1,1,0);wr(36,1,15,0);wr(40,2,1,0);
 wr(44,1,15,0);wr(48,0,15,0);wr(48,1,15,0);
 rd(32,32'h00010003);wr(52,1,15,2);wr(8,1,15,2);
 wr(36,33,15,0);wr(40,5,1,0);wr(44,0,15,0);wr(48,0,15,0);
 rd(32,32'h00020004);wr(52,1,15,0);
 beat(32'h00000201,1);receive(32'h00000000,0,1);receive(0,1,0);
 wr(8,4,15,0);rd(32,0);wr(52,1,15,2);
 wr(36,0,15,0);wr(40,1,1,0);rd(32,1);
 @(negedge aclk);aresetn=0;repeat(3) @(negedge aclk);aresetn=1;
 wr(8,1,15,2);wr(8,4,15,0);rd(32,0);
 $display("CONFIG TRACKING PASS");$finish;
end
initial begin #1000000;$fatal(1,"watchdog");end
endmodule
