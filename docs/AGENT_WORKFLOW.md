# Agent workflow
Lead: approve interface contracts with owner, assign disjoint files, integrate reviewed changes.
Data/ML: bearing/ and data tests; validate real MAT recordings, grouped splits, export manifest.
RTL: new rtl/axi and rtl/integration only; design AXI-Lite and Stream wrappers without editing imported IP.
Verification: own independent protocol scoreboards, assertions and formal properties; freeze acceptance tests before implementation; review counterexamples and proof assumptions.
Implementation: Vivado scripts, XDC, IP packaging and timing evidence; no timing exceptions without justification.
Application: existing bearing/gui.py and host/; distinguish replay, manual inputs and actual hardware outputs.
Reviewer: inspect diffs, test evidence, model provenance and limitations independently of implementation.
Use separate agent sessions or worktrees with disjoint ownership; lead integrates. These are role instructions, not an installed orchestration service.
## Gates
1. Imported IP integrity and original 48-vector and corner-case regression.
2. Real-data model evaluation (pending data).
3. AXI-Lite independent AW/W ordering, strobes, invalid addresses, response stalls and reset.
4. Stream framing, random stalls, no loss/duplication, exact logits and argmax; formal safety where practical.
5. Vivado post-route setup/hold, unconstrained paths, DRC and CDC review at 100 MHz.
6. Physical board parity and latency, multi-thousand-case campaign; owner sign-off.
Record each gate as PASS, FAIL or NOT RUN with logs. Bounded formal checks are not unbounded proofs.
## Local commands
python scripts/check_ip.py
bash scripts/test_ip.sh
python -m unittest discover -s tests
vivado -mode batch -source ip/neural_accelerator/vivado/package_npu_ip.tcl
The last command packages the original non-AXI IP only. AXI implementation, formal harness and integrated Vivado build are subsequent work.
