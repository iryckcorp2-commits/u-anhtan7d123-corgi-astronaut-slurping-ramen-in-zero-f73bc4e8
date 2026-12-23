# u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8

[![make.fun · u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/iryckcorp2-commits/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/iryckcorp2-commits/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

One original picture, drawn entirely in code: a cheerful corgi in a
tiny white spacesuit and glass helmet floats beside a round window
over Earth, slurping instant ramen while escaped noodles and broth
droplets drift away in zero gravity. Caption: ZERO-G RAMEN.

## Run it

```sh
python3 main.py   # writes /output/entry.png, 1024x1024, stdlib only
```

`main.py` renders at 2x supersampling with a hand-written PNG
encoder and a byte-parallel downsample, deterministically, so both
runs write the same bytes. The committed `entry.png` is exactly
what the program writes. Set `MAKEFUN_OUTPUT_DIR` to write the
picture somewhere other than `/output`.
