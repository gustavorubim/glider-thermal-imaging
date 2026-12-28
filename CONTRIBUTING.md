# Contributing to Glider thermal imaging

Thanks for helping improve this project. Keep changes reviewable: open a focused issue or pull request, describe the problem and expected result, and include evidence for the change.

## Development

For a lightweight check of the published results, install NumPy (see [requirements.txt](requirements.txt)) and run `python verify.py` from the checkout. A full study reproduction additionally needs the Python, Blender and CadQuery versions in [the README](README.md#reproduce).

## Before submitting a pull request

Run `python verify.py` after documentation or result-table changes. Full regeneration is a deliberate research run and overwrites generated outputs; keep it outside routine CI. Describe simulated assumptions and uncertainty, and distinguish generated evidence from measured sensor data.

- Keep implementation changes separate from formatting or documentation cleanup. Avoid checking in caches, credentials, or unrelated generated artifacts.
- Describe what you tested and any limitations or skipped checks. Preserve attribution, fixture provenance and reproducibility information.
- For documentation, check relative links, images and diagrams in GitHub's rendered preview.
- Do not use this project for real-world flight operations; examples and results concern simulation or research only.

