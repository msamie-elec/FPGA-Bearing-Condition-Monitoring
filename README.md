# FPGA Bearing Condition Monitoring

**Experimental rolling-bearing health assessment on an FPGA neural-network accelerator.**

This standalone project processes genuine vibration and motor-current recordings to distinguish healthy from damaged rolling bearings using a compact quantised multilayer neural network deployed on a Digilent Arty A7 FPGA.

The measured-data feature extraction, model training and FPGA deployment tools will be migrated here from the research branch of the separate FPGA-Configurable-Neural-Accelerator repository.

**Status:** Application development. A bearing classifier has **not** yet been trained or validated against the original Paderborn raw recordings. The real FPGA accelerator has previously passed arithmetic smoke testing, but that is separate from bearing-fault diagnostic accuracy.

The proposed Paderborn dataset is [available from the university](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download), subject to the dataset's CC BY-NC 4.0 noncommercial licensing terms. We do not redistribute raw third-party recordings.
