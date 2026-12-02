`timescale 1ns/1ps
module tb_bearing_dynamic;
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
 rd(8'h48,32'h42434d33);
 rd(8'h4c,32'h00140001);
 for(model=0;model<3;model=model+1)begin
 wr(8,4,15,0);
 wr(8'h40,model==0?32'h00020408:model==1?32'h02081018:32'h02081010,15,0);
 wr(8'h44,model==0?32'h200:32'h300,15,0);
 wr(12,0,15,0);
 for(l=0;l<(model==0?2:3);l=l+1)begin
 ni=l==0?(model==0?8:model==1?24:16):l==1?(model==0?4:16):8;
 no=l==0?(model==0?4:16):l==1?(model==0?2:8):2;
 for(n=0;n<no;n=n+1)begin
 for(i=0;i<ni;i=i+1)begin wr(36,l*1024+n*32+i,15,0);wr(40,0,1,0);end
 wr(44,l*32+n,15,0);wr(48,n==0?3:7,15,0);
 end end
 wr(52,1,15,0);
 for(k=0;k<(model==0?2:model==1?6:4);k=k+1)beat(0,k==(model==0?1:model==1?5:3));
 receive(32'h00010703,0,1);receive(0,1,0);
 end
 $display("DYNAMIC AXI PASS: 3 topologies");$finish;
end
initial begin #100000000; $fatal(1,"watchdog");end
endmodule
