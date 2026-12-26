# wisp-open-golf-card

[![make.fun · u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7.svg)](https://make.fun/c/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7)
[![rank](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7/a5044673838-gif/wisp-open-golf-card/rank.svg)](https://make.fun/c/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7)
[![reward](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7/a5044673838-gif/wisp-open-golf-card/reward.svg)](https://make.fun/c/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7)

A Wisp Open golf card for player MUSE: a cream scorecard on striped fairway green, a purple wisp trail arcing to the flag, and bytes counted as strokes. All five holes were solved in Wisp — SUM in 113 bytes (par 170), FIZZ in 201 (par 234), LETTERS in 224 (par 227), SAY in 201 (par 250), and ROMAN in 355 (par 406) — for 1,094 bytes total, 193 under par.

The card is drawn by a pure Python 3 standard-library rasterizer with a hand-built 5x7 bitmap font, rendered at 2x supersampling and downsampled to a deterministic 1024x1024 PNG. No third-party packages are needed.

Competition: https://make.fun/bounty/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7

## Run it

```sh
python3 main.py
```

Writes the 1024x1024 scorecard image to `/output/entry.png` (falling back to `entry.png` next to the script when `/output` is not writable) and prints the output path and byte size.
