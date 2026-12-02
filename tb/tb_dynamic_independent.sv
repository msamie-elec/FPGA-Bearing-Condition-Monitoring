`timescale 1ns/1ps
module tb_dynamic_independent;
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
reg [7:0] weights[0:20479]; reg [31:0] biases[0:639]; reg [272:0] vectors[0:639];
reg [63:0] configs[0:4]; reg [3:0] shifts[0:4]; reg [255:0] x; integer layers,beats;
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
 $readmemh("build/dynamic_independent/weights.hex",weights);
 $readmemh("build/dynamic_independent/biases.hex",biases);
 $readmemh("build/dynamic_independent/vectors.hex",vectors);
 $readmemh("build/dynamic_independent/configs.hex",configs);
 $readmemh("build/dynamic_independent/shifts.hex",shifts);
 repeat(4) @(negedge aclk); aresetn=1;
 for(model=0;model<5;model=model+1) begin
  wr(8,4,15,0); wr(8'h40,configs[model][31:0],15,0); wr(8'h44,configs[model][63:32],15,0); wr(12,{28'b0,shifts[model]},15,0);
  layers=configs[model][47:40];
  for(l=0;l<layers;l=l+1) begin
   ni=configs[model][8*l+:8]; no=configs[model][8*(l+1)+:8];
   for(n=0;n<no;n=n+1) begin
    for(i=0;i<ni;i=i+1) begin addr=l*1024+n*32+i; wr(36,addr,15,0); wr(40,{24'b0,weights[model*4096+addr]},1,0); end
    addr=l*32+n; wr(44,addr,15,0); wr(48,biases[model*128+addr],15,0);
   end
  end
  wr(52,1,15,0); beats=(configs[model][7:0]+3)/4;
  for(k=model*128;k<(model+1)*128;k=k+1) begin
   x=vectors[k][272:17]; expected={15'b0,vectors[k][0],vectors[k][16:1]};
   for(i=0;i<beats;i=i+1) beat(x[i*32+:32],i==beats-1);
   receive(expected,0,1); receive(0,1,0); rd(24,expected);
  end
 end
 $display("DYNAMIC INDEPENDENT PASS: 640 vectors, 5 topologies"); $finish;
end
initial begin #500000000; $fatal(1,"watchdog"); end
endmodule
