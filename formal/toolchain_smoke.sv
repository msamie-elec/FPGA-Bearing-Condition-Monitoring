// Actual small elastic-register implementation used only to validate formal tools.
// This is not a proof of the application AXI wrapper or NPU.
module elastic_register (
    input wire clk, rst,
    input wire in_valid,
    input wire [7:0] in_data,
    output wire in_ready,
    output reg out_valid = 0,
    output reg [7:0] out_data = 0,
    input wire out_ready
);
    assign in_ready = !out_valid || out_ready;
    always @(posedge clk) begin
        if (rst) out_valid <= 0;
        else if (in_ready) begin
            out_valid <= in_valid;
            if (in_valid) out_data <= in_data;
        end
    end
endmodule

module toolchain_smoke;
    (* gclk *) reg clk;
    (* anyseq *) reg rst;
    (* anyseq *) reg in_valid;
    (* anyseq *) reg [7:0] in_data;
    (* anyseq *) reg out_ready;
    wire in_ready, out_valid;
    wire [7:0] out_data;
    elastic_register dut (.*);
    reg past_valid = 0;
    always @(posedge clk) begin
        past_valid <= 1;
        if (!past_valid) assume(rst);
        if (past_valid) begin
            if ($past(rst)) assert(!out_valid);
            if (!$past(rst) && $past(out_valid && !out_ready)) begin
                assert(out_valid);
                assert(out_data == $past(out_data));
            end
            if (!$past(rst) && $past(in_ready && in_valid)) begin
                assert(out_valid);
                assert(out_data == $past(in_data));
            end
            if (!$past(rst) && $past(in_ready && !in_valid)) assert(!out_valid);
        end
    end
endmodule
