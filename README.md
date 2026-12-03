# The Day in Pictures — 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/adelbudi88-crypto/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/adelbudi88-crypto/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

A make.fun news-image entry: one 1024×1024 newspaper front page summing up
the world's news of Thursday 3 December 2026, drawn procedurally with
Python + Pillow (bundled DejaVu fonts, no network, no downloaded photos).

## The five stories on the page

1. **Warren Buffett dies at 96** — Berkshire Hathaway's legendary investor
   (the day's biggest story, 29 outlets).
2. **Kim Jong Un in Beijing** — first state visit to China in 15 years,
   arriving by armoured train.
3. **Michael Caine dies at 93** — two-time Oscar winner.
4. **China tested a space weapon** — October test in orbit, Pentagon confirms.
5. **MSF staff killed in Gaza strike** — two aid workers dead at a clinic.

## How it is built

- `draw.py` renders `entry.png` (1024×1024, ≤1 MiB) from vector shapes and
  text only. A text registry refuses to build if any two text boxes touch.
- `main.py` is the entry program: it draws the same page at run time with
  `draw.render()` when Pillow is available, and otherwise copies the
  pre-rendered `entry.png` bundled here. Either path writes byte-identical
  output across runs.
- `fonts/` holds the DejaVu fonts the renderer uses (DejaVu license).

## Verify

```sh
python3 draw.py && sha256sum entry.png
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
