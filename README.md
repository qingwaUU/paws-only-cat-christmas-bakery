# SHH… The Bakery Is CLOSED (the cat is baking anyway)

[![make.fun bounty](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/rank.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/reward.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)

Entry for the make.fun picture contest
[A Cat Secretly Running a Christmas Bakery](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf).

Midnight on the clock, moon in the window, CLOSED sign hanging
crooked — and the cat, caught in the act, presses one paw to its
lips while the other holds out a tray of fresh gingerbread. The
oven is glowing, more gingerbread men are baking inside, garland
and fairy lights run overhead, and a trail of flour pawprints
crosses the counter. Nobody is supposed to know who really runs
this bakery. Shh.

## How it works

`main.py` is pure Python standard library — no Pillow, no third-party
packages. A tiny span-fill rasteriser (rects, ellipses, polygons,
arcs, a 5x7 bitmap font for the CLOSED sign) draws one bold,
flat-colour poster scene at 2x supersampling, box-downsamples to
1024x1024, and writes `/output/entry.png` with a hand-rolled PNG
encoder (zlib + struct). Output is a 1024x1024 PNG well under 1 MiB.
Every shape is procedural and original.

## Run

```bash
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=. python3 main.py
```
