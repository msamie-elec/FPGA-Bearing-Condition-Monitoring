# Dataset licensing and local import

The repository's **MIT licence is for project-owned code and documentation**. It does not grant rights over imported or downloaded measurements.

- Paderborn: download recordings from the [official university site](https://mb.uni-paderborn.de/kat/forschung/bearing-datacenter/data-sets-and-download). The university states CC BY-NC 4.0; comply with its conditions, including noncommercial-use limits and attribution. Do not redistribute the raw archives in this repository.
- Other sources: users may import their own bearing data where they have rights. MAT replay uses a specific X/Y measurement schema; other formats can be converted with the project's conversion pipeline or adapted. Check channel, labels, timestamp, units and model preprocessing compatibility.
- Local location: extract/download datasets under `data/` in the unzipped repository. The Main workspace import control permits recordings from another accessible directory. `.gitignore` excludes the default folder.
- Model: the bundled JSON is an experimental example. Do not conflate exact FPGA/Python parity with validated bearing diagnostic accuracy.
