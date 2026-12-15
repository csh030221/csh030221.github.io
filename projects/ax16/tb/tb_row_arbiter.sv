// A per-row oracle checks the rotating scan without duplicating its algorithm.
// Each vector is a new arbitration snapshot, not a complete DMA transaction.
`timescale 1ns/1ps
module tb_row_arbiter;
    reg clk = 0, rst_n = 0;
    reg [5:0] request = 0, write = 0;
    reg [5:0][17:0] row = 0;
    wire [5:0] grant;
    integer head = 0, checks = 0;
    integer mode, code, i, digits;

    row_arbiter dut (.*);

    // The earliest request for a row decides whether the winning set
    // contains that writer alone or all readers of that row.
    task automatic check_cycle;
        integer p, q, winner, rank, best;
        reg [5:0] expected;
        begin
            #2;
            expected = 0;
            for (p = 0; p < 6; p = p + 1) begin
                if (rst_n && request[p]) begin
                    best = 6;
                    winner = p;
                    for (q = 0; q < 6; q = q + 1) begin
                        rank = (q + 6 - head) % 6;
                        if (request[q] && row[q] == row[p] && rank < best) begin
                            winner = q;
                            best = rank;
                        end
                    end
                    expected[p] = (winner == p) || (!write[winner] && !write[p]);
                end
            end
            if (grant !== expected)
                $fatal(1, "head=%0d req=%b wr=%b row=%h expected=%b got=%b",
                       head, request, write, row, expected, grant);
            if (!rst_n) head = 0;
            else if (expected != request) head = (head + 1) % 6;
            checks = checks + 1;
            clk = 1;
            #2;
            clk = 0;
        end
    endtask

    initial begin
        // Synchronous reset with pending requests, then a sustained collision.
        request = 6'b111111;
        write = 6'b011111;
        check_cycle();
        rst_n = 1;
        repeat (6) check_cycle();

        // Four DMA ports (idle/read/write), RX (idle/write), TX (idle/read).
        // Cover all 324 request patterns under four address assignments.
        for (mode = 0; mode < 4; mode = mode + 1) begin
            for (i = 0; i < 6; i = i + 1)
                case (mode)
                    0: row[i] = 18'h3ffff;
                    1: row[i] = i;
                    2: row[i] = (i % 2) << 9; // same lower nine bits
                    3: row[i] = 18'h3fe00 + i / 2; // same upper nine bits
                endcase
            for (code = 0; code < 324; code = code + 1) begin
                digits = code;
                for (i = 0; i < 4; i = i + 1) begin
                    request[i] = (digits % 3) != 0;
                    write[i] = (digits % 3) == 2;
                    digits = digits / 3;
                end
                request[5:4] = digits;
                write[5:4] = 2'b01;
                // A contended pattern traverses all six priority starts.
                repeat (6) check_cycle();
            end
        end
        // A conflict-free cycle must preserve the current priority.
        row = 0;
        check_cycle();
        request = 0;
        check_cycle();
        request = 6'b111111;
        check_cycle();
        rst_n = 0;
        check_cycle();
        rst_n = 1;
        check_cycle();
        $display("PASS: %0d arbitration snapshots", checks);
        $finish;
    end
endmodule
