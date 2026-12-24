# Signed in Flour — Christmas Orders, Approved by Paw

[![make.fun bounty](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/rank.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![make.fun reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/qingwaUU/paws-only-cat-christmas-bakery/reward.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)

Entry for the make.fun picture contest
[A Cat Secretly Running a Christmas Bakery](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf).

Just past midnight, humans gone, ovens still glowing — and the cat is
signing off the Christmas order ledger. Mince pies, yule log, stollen,
biscuits: every line checked, pencil in one paw, the other paw still
pressed to the page it just signed, flour on the pads. The signature
is a pawprint. That is who really runs this bakery.

## How it works

`main.py` is pure Python standard library — no Pillow, no third-party
packages. A tiny span-fill rasteriser (rects, ellipses, polygons,
Catmull-Rom curves, a 5x7 bitmap font) draws the storybook scene at
2x supersampling, box-downsamples to 1024x1024, and writes
`/output/entry.png` with a hand-rolled PNG encoder (zlib + struct).
Output is a 1024x1024 PNG well under 1 MiB.

## Run

```bash
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=. python3 main.py
```
