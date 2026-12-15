// Portable model of the AX16 global SRAM grant policy.
// The requester holds its address and direction until grant is asserted.
// P0..3 are DMA groups, P4 is ingress, P5 is egress. Bit 0 denotes P0.
module row_arbiter (
    input  wire             clk,
    input  wire             rst_n,
    input  wire [5:0]       request,
    input  wire [5:0]       write,
    input  wire [5:0][17:0] row,
    output reg  [5:0]       grant
);
    reg [2:0] start;
    reg contention;
    integer offset, port, prior;
    reg blocked;

    // Each read may share its row with other readers. A writer needs
    // exclusive access. Compare against winners, not against pending losers.
    always @* begin
        grant = 6'b0;
        for (offset = 0; offset < 6; offset = offset + 1) begin
            port = start + offset;
            if (port >= 6) port = port - 6;
            blocked = 1'b0;
            for (prior = 0; prior < 6; prior = prior + 1)
                if (grant[prior] && row[port] == row[prior] &&
                    (write[port] || write[prior]))
                    blocked = 1'b1;
            grant[port] = rst_n && request[port] && !blocked;
        end
        contention = |(request & ~grant);
    end

    always @(posedge clk) begin
        if (!rst_n)
            start <= 0;
        else if (contention)
            start <= (start == 5) ? 0 : start + 1'b1;
    end
endmodule
