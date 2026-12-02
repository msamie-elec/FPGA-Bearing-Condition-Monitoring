`timescale 1ns/1ps
// Project 4 wrapper; protected NPU is instantiated without modification.
module bearing_axi_npu(
 input wire aclk, aresetn,
 input wire [7:0] s_axi_awaddr, input wire s_axi_awvalid, output wire s_axi_awready,
 input wire [31:0] s_axi_wdata, input wire [3:0] s_axi_wstrb, input wire s_axi_wvalid, output wire s_axi_wready,
 output reg [1:0] s_axi_bresp, output reg s_axi_bvalid, input wire s_axi_bready,
 input wire [7:0] s_axi_araddr, input wire s_axi_arvalid, output wire s_axi_arready,
 output reg [31:0] s_axi_rdata, output reg [1:0] s_axi_rresp, output reg s_axi_rvalid, input wire s_axi_rready,
 input wire [31:0] s_axis_tdata, input wire s_axis_tvalid, output wire s_axis_tready, input wire s_axis_tlast,
 output wire [31:0] m_axis_tdata, output wire m_axis_tvalid, input wire m_axis_tready, output wire m_axis_tlast, output wire model_ready
);
 localparam IDLE=0, SECOND=1, DRAIN=2, LAUNCH=3, RUN=4, OUT0=5, OUT1=6;
 reg [2:0] state;
 reg aw_pending,w_pending; reg [7:0] aw; reg [31:0] wd; reg [3:0] ws;
 reg ready_model,loading,result_valid,sticky_error,stream_job;
 assign model_ready = aresetn && ready_model;
 reg [3:0] shift_q; reg [255:0] features_q;
 reg [31:0] result_q,cycles_q,elapsed;
 reg [11:0] wa; reg [6:0] ba;
 // Row-addressed bitmap: 128 rows of 32 weights, plus four bias rows.
 // No array-wide reset: BEGIN_LOAD clears one row per cycle before acknowledging.
 reg [31:0] seen_mem [0:131];
 reg [31:0] seen_word;
 reg [7:0] seen_row, clear_row;
 reg [4:0] seen_bit;
 localparam CFG_IDLE=0, CFG_CLEAR=1, CFG_READ=2, CFG_WRITE=3,
            CFG_COUNT=4, CFG_CHECK=5;
 reg [2:0] cfg_state;
 reg [2:0] count_layer;
 reg [5:0] count_rows;
 reg [15:0] count_w, count_b;
 wire [31:0] seen_mask=32'b1 << seen_bit;
 wire cfg_busy=cfg_state!=CFG_IDLE;
 always @(posedge aclk) begin
   if(aresetn && cfg_state==CFG_CLEAR) seen_mem[clear_row]<=0;
   else if(aresetn && cfg_state==CFG_WRITE) seen_mem[seen_row]<=seen_word | seen_mask;
   if(aresetn && cfg_state==CFG_READ) seen_word<=seen_mem[seen_row];
 end
 reg [5:0] dims [0:4]; reg [2:0] layers; reg [3:0] beat;
 integer j;
 reg [15:0] nw,nb;
 reg weight_we,bias_we; reg [7:0] weight_data; reg [31:0] bias_data;
 wire nvalid,nerror,nbusy; wire [2:0] winner; wire [63:0] logits;
 wire commit=aw_pending && w_pending && !s_axi_bvalid;
 wire reserved=state!=IDLE || cfg_busy;
 wire [31:0] mask={{8{ws[3]}},{8{ws[2]}},{8{ws[1]}},{8{ws[0]}}};
 wire [31:0] cmd=wd & mask;
 function automatic [31:0] merge(input [31:0] oldval, input [31:0] byte_mask, input [31:0] selected_data); merge=(oldval & ~byte_mask)|selected_data; endfunction
 wire weight_ok=wa[11:10]<layers && wa[9:5]<dims[{1'b0,wa[11:10]}+3'd1] && wa[4:0]<dims[wa[11:10]];
 wire bias_ok=ba[6:5]<layers && ba[4:0]<dims[{1'b0,ba[6:5]}+3'd1];
 wire [31:0] merged_shift=merge({28'b0,shift_q},mask,cmd), merged_wa=merge({20'b0,wa},mask,cmd), merged_ba=merge({25'b0,ba},mask,cmd);
 wire writable=aw==8'h08 || aw==8'h0c || aw==8'h10 || aw==8'h14 || aw==8'h24 || aw==8'h28 || aw==8'h2c || aw==8'h30 || aw==8'h34 || aw==8'h40 || aw==8'h44 || (aw>=8'h50 && aw<=8'h6c && aw[1:0]==0);
 assign s_axi_awready=aresetn && !aw_pending && !s_axi_bvalid && !cfg_busy;
 assign s_axi_wready=aresetn && !w_pending && !s_axi_bvalid && !cfg_busy;
 assign s_axi_arready=aresetn && !s_axi_rvalid;
 assign s_axis_tready=aresetn && ((state==IDLE && !commit && !cfg_busy)||state==SECOND||state==DRAIN);
 assign m_axis_tvalid=aresetn && (state==OUT0||state==OUT1);
 assign m_axis_tlast=state==OUT1;
 assign m_axis_tdata=state==OUT1?cycles_q:result_q;
 npu_accelerator_ip npu(.clk(aclk),.rst(!aresetn),.start(state==LAUNCH),.features(features_q),.layer_count(layers),.input_size(dims[0]),.size0(dims[1]),.size1(dims[2]),.size2(dims[3]),.size3(dims[4]),.shift(shift_q),.weight_we(weight_we & aresetn),.weight_addr(wa),.weight_data(weight_data),.bias_we(bias_we & aresetn),.bias_addr(ba),.bias_data(bias_data),.busy(nbusy),.valid(nvalid),.error(nerror),.predicted_class(winner),.outputs(logits));
 task automatic reject_write; begin s_axi_bresp<=2; sticky_error<=1; end endtask
 task automatic packet_error(input [7:0] code); begin result_q<={code,24'b0}; cycles_q<=0; result_valid<=1; sticky_error<=1; state<=OUT0; end endtask
 always @(posedge aclk) begin
 if(!aresetn) begin
 state<=IDLE; aw_pending<=0;w_pending<=0;aw<=0;wd<=0;ws<=0;
 s_axi_bvalid<=0;s_axi_bresp<=0;s_axi_rvalid<=0;s_axi_rresp<=0;s_axi_rdata<=0;
 ready_model<=0;loading<=0;result_valid<=0;sticky_error<=0;stream_job<=0;shift_q<=4;features_q<=0;
 result_q<=0;cycles_q<=0;elapsed<=0;wa<=0;ba<=0;cfg_state<=CFG_IDLE;clear_row<=0;seen_row<=0;seen_bit<=0;count_layer<=0;count_rows<=0;count_w<=0;count_b<=0;nw<=0;nb<=0;
 layers<=3;dims[0]<=8;dims[1]<=16;dims[2]<=8;dims[3]<=2;dims[4]<=0;beat<=0;weight_we<=0;bias_we<=0;weight_data<=0;bias_data<=0;
 end else begin
 weight_we<=0;bias_we<=0;
 if(s_axi_bvalid && s_axi_bready) s_axi_bvalid<=0;
 if(s_axi_rvalid && s_axi_rready) s_axi_rvalid<=0;
 if(s_axi_awready && s_axi_awvalid) begin aw<=s_axi_awaddr;aw_pending<=1;end
 if(s_axi_wready && s_axi_wvalid) begin wd<=s_axi_wdata;ws<=s_axi_wstrb;w_pending<=1;end
 if(s_axi_arready && s_axi_arvalid) begin
 s_axi_rvalid<=1;s_axi_rresp<=0;s_axi_rdata<=0;
 case(s_axi_araddr)
 8'h00:s_axi_rdata<=32'h42434d31;
 8'h04:s_axi_rdata<={27'b0,loading,ready_model,sticky_error,result_valid,reserved};
 8'h08,8'h28,8'h30,8'h34:s_axi_rdata<=0;
 8'h0c:s_axi_rdata<={28'b0,shift_q};
 8'h10:s_axi_rdata<=features_q[31:0];8'h14:s_axi_rdata<=features_q[63:32];
 8'h18:s_axi_rdata<=result_q;8'h1c:s_axi_rdata<=cycles_q;8'h20:s_axi_rdata<={nb,nw};
 8'h24:s_axi_rdata<={20'b0,wa};8'h2c:s_axi_rdata<={25'b0,ba};8'h38:s_axi_rdata<={2'b0,dims[3],2'b0,dims[2],2'b0,dims[1],2'b0,dims[0]};
 8'h40:s_axi_rdata<={2'b0,dims[3],2'b0,dims[2],2'b0,dims[1],2'b0,dims[0]};
 8'h44:s_axi_rdata<={21'b0,layers,2'b0,dims[4]};
 8'h48:s_axi_rdata<=32'h42434d33;
 8'h4c:s_axi_rdata<=32'h00140001; // FBCM20 candidate 1
 default:s_axi_rresp<=2;
 endcase end
 if(commit) begin
 aw_pending<=0;w_pending<=0;s_axi_bvalid<=1;s_axi_bresp<=0;
 if(!writable) reject_write();
 else if(ws!=0) case(aw)
 8'h08:case(cmd)
 0: ;
 1:if(!reserved && ready_model) begin stream_job<=0;result_valid<=0;state<=LAUNCH;end else reject_write();
 2:begin result_valid<=0;sticky_error<=0;end
 4:if(!reserved) begin loading<=1;ready_model<=0;cfg_state<=CFG_CLEAR;clear_row<=0;s_axi_bvalid<=0;nw<=0;nb<=0;result_valid<=0;sticky_error<=0;end else reject_write();
 default:reject_write();endcase
 8'h0c:if(!reserved && loading && merged_shift<=15) shift_q<=merged_shift[3:0];else reject_write();
 8'h10:if(!reserved) features_q[31:0]<=merge(features_q[31:0],mask,cmd);else reject_write();
 8'h14:if(!reserved) features_q[63:32]<=merge(features_q[63:32],mask,cmd);else reject_write();
 8'h24:if(!reserved && loading && merged_wa<=4095) wa<=merged_wa[11:0];else reject_write();
 8'h28:if(!reserved && loading) begin
 if(ws[0]) begin if(weight_ok) begin weight_we<=1;weight_data<=wd[7:0];seen_row<={1'b0,wa[11:5]};seen_bit<=wa[4:0];cfg_state<=CFG_READ;s_axi_bvalid<=0;end else reject_write();end
 end else reject_write();
 8'h2c:if(!reserved && loading && merged_ba<=127) ba<=merged_ba[6:0];else reject_write();
 8'h30:if(!reserved && loading && ws==15 && bias_ok) begin bias_we<=1;bias_data<=wd;seen_row<=8'd128+{6'b0,ba[6:5]};seen_bit<=ba[4:0];cfg_state<=CFG_READ;s_axi_bvalid<=0;end else reject_write();
 8'h40:if(!reserved && loading && nw==0 && nb==0 && ws==15 && cmd[7:0]>=1 && cmd[7:0]<=32 && cmd[15:8]>=1 && cmd[15:8]<=32 && cmd[23:16]<=32 && cmd[31:24]<=32) begin dims[0]<=cmd[5:0];dims[1]<=cmd[13:8];dims[2]<=cmd[21:16];dims[3]<=cmd[29:24];end else reject_write();
 8'h44:if(!reserved && loading && nw==0 && nb==0 && ws==15 && cmd[7:0]<=32 && cmd[31:8]>=1 && cmd[31:8]<=4) begin layers<=cmd[10:8];dims[4]<=cmd[5:0];end else reject_write();
 8'h50,8'h54,8'h58,8'h5c,8'h60,8'h64,8'h68,8'h6c:if(!reserved) features_q[((aw-8'h50)>>2)*32+:32]<=merge(features_q[((aw-8'h50)>>2)*32+:32],mask,cmd);else reject_write();
 8'h34:if(!reserved && loading && ws[0] && cmd==1 && dims[layers]==2 && (layers<2 || dims[2]>0) && (layers<3 || dims[3]>0) ) begin count_layer<=0;count_rows<=dims[1];count_w<=0;count_b<=0;cfg_state<=CFG_COUNT;s_axi_bvalid<=0;end else reject_write();
 default:reject_write();endcase
 end
 // Serialize slow configuration operations; AXI response is held until complete.
 case(cfg_state)
 CFG_CLEAR:if(clear_row==131) begin cfg_state<=CFG_IDLE;s_axi_bvalid<=1;end else clear_row<=clear_row+1'b1;
 CFG_READ:cfg_state<=CFG_WRITE;
 CFG_WRITE:begin
   if((seen_word & seen_mask)==0) begin
     if(seen_row<128) nw<=nw+1'b1;else nb<=nb+1'b1;
   end
   cfg_state<=CFG_IDLE;s_axi_bvalid<=1;
 end
 // Count one neuron per cycle, avoiding parallel runtime multipliers.
 CFG_COUNT:begin
   if(count_rows!=0) begin count_w<=count_w+{10'b0,dims[count_layer]};count_b<=count_b+1'b1;count_rows<=count_rows-1'b1;end
   else if(count_layer+3'd1==layers) cfg_state<=CFG_CHECK;
   else begin count_layer<=count_layer+1'b1;count_rows<=dims[count_layer+3'd2];end
 end
 CFG_CHECK:begin
   if(nw==count_w && nb==count_b) begin ready_model<=1;loading<=0;end else reject_write();
   cfg_state<=CFG_IDLE;s_axi_bvalid<=1;
 end
 default:;
 endcase
 case(state)
 IDLE:if(s_axis_tready && s_axis_tvalid) begin stream_job<=1;features_q[31:0]<=s_axis_tdata;beat<=1;if(s_axis_tlast) begin if(dims[0]>4) packet_error(2);else if(!ready_model) packet_error(1);else state<=LAUNCH;end else if(dims[0]<=4) state<=DRAIN;else state<=SECOND;end
 SECOND:if(s_axis_tready && s_axis_tvalid) begin features_q[beat*32+:32]<=s_axis_tdata;beat<=beat+1'b1;if(s_axis_tlast) begin if((beat+1)*4<dims[0] || beat*4>=dims[0]) packet_error(2);else if(!ready_model) packet_error(1);else state<=LAUNCH;end else if((beat+1)*4>=dims[0]) state<=DRAIN;end
 DRAIN:if(s_axis_tready && s_axis_tvalid && s_axis_tlast) packet_error(2);
 LAUNCH:begin elapsed<=0;state<=RUN;end
 RUN:begin elapsed<=elapsed+1'b1;if(nvalid) begin
 result_q<=nerror?32'h03000000:{8'b0,7'b0,winner[0],logits[15:0]};cycles_q<=nerror?0:elapsed+1'b1;result_valid<=1;if(nerror) sticky_error<=1;state<=stream_job?OUT0:IDLE;
 end end
 OUT0:if(m_axis_tready) state<=OUT1;
 OUT1:if(m_axis_tready) state<=IDLE;
 default:state<=IDLE;
 endcase
 end end
endmodule
