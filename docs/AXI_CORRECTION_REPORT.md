# AXI correction and transport checkpoint

The observed 0x20 readback was 0x00010001 instead of 0x001a0110. The original continuous assignments invoked merge() with only the old register as argument; mask and cmd were implicit external dependencies. This can leave the merged address stale in event-driven simulation. All merge calls now explicitly pass both dependencies. The register contract and expected counts are unchanged. Root cause remains a hypothesis until RTL regression passes.

Added directed address readback, partial byte write and duplicate weight/bias count checks. Added separate Project 4 UART host codec with fake-transport tests; no legacy driver changes. Hardware UART bridge and GUI connection remain pending.

Executed in review environment: 26 Python tests PASS; nine imported Git blobs PASS; 4096 golden vectors generated. Icarus/Vivado unavailable here: corrected RTL compilation, simulation, formal, implementation and hardware NOT RUN. No classifier accuracy claim. Apply only listed files at repository root; no imported IP modifications.
