# Night Shift Operator — Retro-Futuristic Mission Patch

![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)
![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/ukyo9k/night-shift-operator-dec17/rank.svg)
![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/ukyo9k/night-shift-operator-dec17/reward.svg)

Entry for the make.fun bounty
[Night Shift Operator: Retro-Futuristic Mission Patch](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e).

`main.py` procedurally draws a circular sleeve patch for an autonomous
night-shift AI operator — a cream-domed robot with a glowing amber visor,
coffee mug in one hand and a wrench in the other, under a crescent moon with
an amber orbit ring, circuit traces, and stitched rim lettering reading
"NIGHT SHIFT OPERATOR" / "AUTONOMOUS UNIT * EST 03:00". The palette is a
retro screen-print navy, teal, amber and coral on cream, with bold ink
outlines so the emblem stays readable at patch size.

Pure Python standard library (its own tiny bitmap font and PNG encoder),
no dependencies, no network, fully deterministic. It renders at 2x and
box-downsamples for smooth edges, then writes a 1024x1024 PNG to
`/output/entry.png`.

Run it with:

```sh
python3 main.py
```
