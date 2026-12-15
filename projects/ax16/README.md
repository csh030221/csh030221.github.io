# A 16-Core NPU Board for Natural-Language Control of the DYNAMIXEL AX-12A Motor via Standalone Inference with a stories260K-Based Language Model

[Engineering CV](https://csh030221.github.io/#ax16) · [SystemVerilog arbiter](rtl/row_arbiter.sv) · [Data formats](tools/board_io.py) · [Benchmark data](results/)

A six-person digital design project at Kyung Hee University, November–December 2026. We extended our [12-bit matrix NPU](https://github.com/csh030221/12bit-matrix-npu-etri-500nm) into a multi-chip inference system. A small transformer selects the intent of an English command. Firmware checks the arguments and emits DYNAMIXEL packets. The board targets the AX-12A. For the bench test, we ran a gate-level simulation and sent the resulting packets to a physical AX-12W servo through a PC and U2D2.

**My contribution.** I led system architecture, board RTL and physical implementation. I developed the CPU and NPU instruction sets and assembler, fine-tuned the stories260K classifier, quantized the weights to six bits and built the image compiler. I also integrated the interactive motor demo. The verification and implementation results below are team results.

## Run the portable examples

From this directory, use Python 3.9 or newer for the data examples and Icarus Verilog with SystemVerilog support for the arbiter. No PDK, trained checkpoint, external Python package or motor is required.

```sh
python tools/board_io.py
python tools/results.py
iverilog -g2012 -s tb_row_arbiter -o arbiter.vvp rtl/row_arbiter.sv tb/tb_row_arbiter.sv
vvp arbiter.vvp
```

- [board_io.py](tools/board_io.py) checks all 4,096 pairs of signed six-bit codes, quantization endpoints and token packing. Two weight codes share each 12-bit memory word. The first token occupies the low 12 bits of a 48-bit input word.
- [results.py](tools/results.py) recalculates throughput, mean latency and accuracy from the included measurements. It does not run inference or retrain the model.
- [The testbench](tb/tb_row_arbiter.sv) checks **7,788 arbitration snapshots** against an independent per-row reference. The portable implementation models the grant policy at the memory interface. The original implementation split the address comparators and priority logic across chips.

## From tokens to a servo packet

```mermaid
flowchart TD
    A["Host tokenizer · 32 token slots"] -->|"8 × 48-bit words"| B["RX · P4"]
    B --> C["Global SRAM model · 1.5 MiB"]
    C <-->|"P0–P3"| D["4 DMA groups"]
    E["CPU and descriptor ROM"] --> D
    D <--> F["4 NPUs per group · 1,024 × 12 local SRAM per core"]
    C --> G["TX · P5"]
    G --> H["PC relay and U2D2"]
    H <--> I["AX-12W servo"]
    H -->|"Position feedback"| B
```

The host supplies token IDs. The simulated board computes the class scores, extracts numeric arguments and generates the packets. The classifier has 15 motor intents and one reject class. For example, a request for 400 degrees can be classified as an absolute move and still be rejected by the firmware because the angle exceeds 300 degrees.

The training set contained 3,996 sentences. We selected epoch 9 of 14 using macro-F1 on 38 validation sentences, with cross-entropy loss as the tie-breaker. Validation macro-F1 reached **0.9661**. We used symmetric quantization from −31 to +31 for the signed multiplier inputs.

| W6 software evaluation | Correct intent | Correct final 48-bit command |
| --- | ---: | ---: |
| Test | 55/61 (90.2%) | 60/61 (98.4%) |
| Additional evaluation | 35/40 (87.5%) | 38/40 (95.0%) |

The [per-intent counts](results/accuracy.csv) exclude the 16 fixed demonstration inputs. Eight misclassified requests were correctly rejected by the argument checks. Three errors remained across the two sets, including a valid 240-degree request that was rejected.

## Why six ports helped

Four DMA groups share global SRAM with one input writer and one output reader. Two requests conflict only when they target the same row and at least one writes. The arbiter rotates the starting priority during contention. Multiple readers can share a row, and unrelated rows can advance together.

![RTL throughput as a function of rows transferred per stream](results/bandwidth.svg)

We replayed a single-port limit by permitting just one grant per cycle on the same board RTL. Both runs used the same firmware, memory model and 75 ns simulation clock period.

| Workload | Single-port limit | Six ports | Effect |
| --- | ---: | ---: | ---: |
| [Six non-overlapping streams](results/stream.csv), 512 rows each | 3,088 cycles | 542 cycles | 5.70× throughput |
| Aggregate bandwidth, 18,432 bytes | 79.59 MB/s | 453.43 MB/s | 373.84 MB/s gain |
| [Full inference](results/inference.csv), mean of 16 inputs | 1.695 s | 1.568 s | 7.52% lower latency |

Full inference also includes computation in local memory and control overhead. The 5.70× gain applies only to the transfer benchmark. Latencies are cycle counts multiplied by the clock period. They exclude host simulation time and physical motion.

## Implementation and checks

- **ASIC flow.** We targeted 500 nm CMOS and at most 28 pins per chip. All 26 routed support designs passed 209 DRC checks each and matched the top-level source in LVS. MOSFET reduction warnings remained. Timing reports predate the final routing edits, so the 75 ns simulation period is not a final silicon timing claim.
- **Board verification.** The gate model combined routed support logic, 16 synthesized NPU instances and external memory models. In Verilator, all 96 output words across 16 fixed inputs matched the reference. The team's gate-level UVM regression checked 150 output words across 25 cases and detected three injected faults. These checks measure agreement with a reference, independently of language accuracy.
- **Bench demonstration.** We observed approximately 90 degrees of rotation on an AX-12W. The final position response was unavailable, so angular accuracy remains unmeasured.

This public example contains a standalone RTL model, its testbench, offline packing examples and numerical summaries. It omits foundry libraries, design databases, netlists, layouts, timing files, course materials, model artifacts and private team logs.
