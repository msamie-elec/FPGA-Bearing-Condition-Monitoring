# Illustrated engineering guide
Extract this patch over FBCM_5. Launch `py -m bearing.monitor` and open Help.
Eight PNG figures are stored under `bearing/help_assets`. They are loaded relative to the module, not the working directory. To revise, edit `generate.py` and run it with Pillow and DejaVu Sans installed, or replace a PNG with the same name (1000 px wide recommended). Pillow is only needed for authoring; Tk loads PNG natively. No RTL or model changes.
Evidence: FBCM_4 optimisation JSON, prior user regression screenshots and FBCM_5 guide. Serial 64-case result is not asserted without a pass log. Mechanical and measurement diagrams are illustrative. Reserved test and physical board validation remain pending.
