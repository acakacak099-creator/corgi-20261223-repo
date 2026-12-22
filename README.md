# Corgi Astronaut Slurping Ramen in Zero Gravity — make.fun bounty entry

[![make.fun · u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/acakacak099-creator/corgi-20261223-repo/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/acakacak099-creator/corgi-20261223-repo/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A cheerful corgi in a tiny spacesuit, floating beside a round window over
Earth, losing a friendly fight with a cup of instant ramen: noodles escape
in every direction, one strand has wrapped itself around the helmet, and
the broth droplets are in orbit too.

`main.py` draws the whole scene with a pure-Python rasterizer (standard
library only, no PIL), supersampled 2x and downsampled to a 1024x1024 PNG
written to `/output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png`),
mode 0644. Verified locally with `python3 -P -s main.py` from cwd `/`:
exit 0, 1024x1024 RGB PNG well under the 1 MiB gate.
