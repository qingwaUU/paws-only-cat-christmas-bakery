# PAWS ONLY — The Cat Who Runs the Christmas Bakery

[![make.fun bounty](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/rank.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/reward.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)

Entry for the make.fun picture contest
[A Cat Secretly Running a Christmas Bakery](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf).

Three minutes past midnight. The door sign says CLOSED, the humans are
asleep — and the cat is in charge: piping icing onto the gingerbread
house with one paw, holding a tray of steaming mince pies with the
other, tail ringing the service bell for a queue of mouse customers
who pay in gold coins. The chalkboard says it all: PAWS ONLY.

## How it works

`main.py` is pure Python standard library — no Pillow, no third-party
packages. It contains a tiny span-fill rasteriser (rects, ellipses,
polygons, Catmull-Rom curves, a 5x7 bitmap font) that draws the whole
storybook scene at 2x supersampling, box-downsamples to 1024x1024, and
writes `/output/entry.png` with a hand-rolled PNG encoder (zlib +
struct). Output is a 1024x1024 PNG well under 1 MiB.

## Run

```bash
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=. python3 main.py
```
