# Publishing the complete FBCM_62 GitHub source release

The ZIP beside this note contains the full project source, approved launcher, navigation and narrative System Overview, IP source/manifest, RTL tests, dashboards, documentation, model fixture, authored graphics, and GitHub Actions workflow. It deliberately excludes raw Paderborn MAT recordings, local Vivado `build/` products, caches and the redistribution-unconfirmed motor photo.

## Automatic Windows publication

1. Extract `FPGA-Bearing-Condition-Monitoring-main.zip` to a **new** folder (do not merge it into an older FBCM_N folder).
2. Ensure **Git for Windows** is installed and your GitHub credentials have write permission to `msamie-elec/FPGA-Bearing-Condition-Monitoring`.
3. In PowerShell at that extracted folder, run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\PUBLISH_TO_GITHUB.ps1 -PublishToMain
```

This first runs the IP integrity and Python tests; then clones the existing repository, keeps its complete Git history, replaces obsolete tracked files with the clean FBCM_62 source, commits to `release/fbcm62-2026-12-02`, pushes that branch, and **fast-forwards `main`**. There is **no force push**. A normal GitHub credential prompt may appear.

To publish a **review branch only**, omit `-PublishToMain` and inspect the GitHub PR before merging.

**Do not use `git push --force`** if another author has modified `main`; bring the release branch up to date and review differences instead. The script does not touch `FPGA-Edge-AI-Inference-Accelerator` or `FPGA-Configurable-Neural-Accelerator`.

## After publication

Open [the repository](https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring), confirm rendered README diagrams and local image links, review GitHub Actions results, and inspect branch/commit provenance. It is currently a **private** GitHub repository; making it public is a separate owner choice after checking all source artwork, model distribution permissions and licence terms.

This environment used NiceGUI 3.19.0 on Linux Python 3.13.5 for source/server validation; the NiceGUI wheel bundle was not committed to the repository. Browser screenshot testing was blocked by the environment's local network policy, so visually confirm the final navigation, narrative and typography in your normal Windows browser before public release.

## Licensing and project separation

The repository's `LICENSE` is MIT for author-owned project software/documentation. University data remain excluded; see `docs/DATA_LICENSE_AND_IMPORT.md`. The separate `FPGA-Edge-AI-Inference-Accelerator` repository is linked but never touched by the publishing script.

## Run from the unzipped folder

In PowerShell in `FPGA-Bearing-Condition-Monitoring-main` run `./PUBLISH_TO_GITHUB.ps1` to publish a review branch, then merge its PR on GitHub, or use `./PUBLISH_TO_GITHUB.ps1 -PublishToMain` to update the default branch after the prepublish checks. GitHub credentials and Git for Windows are required.
