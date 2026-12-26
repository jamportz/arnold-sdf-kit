# Writing machine

![Writing machine: frame 121](writer.jpg)

**Three cams turn a handwritten word into the motion of a pen.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/writer.webp)](https://jamportz.github.io/arnold-sdf-kit/video/writer.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/writer.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py writer 121      # from the white-table folder
```

Turn the handle and the machine writes "Arnold". The word is stored in the edges of two brass cams. A third cam lowers the paper between strokes.

## 1. How fast a hand moves

Hands slow down in bends. The rule measured in people is the two-thirds power law. In terms of the speed $`v`$ along the path and its curvature $`\kappa`$:

```math
v\propto\kappa^{-1/3}
```

[`timed`](hand.py#L112-L158) draws the word as three pen strokes through smooth splines, gives each point this speed, and adds up the time. A little is added to $`\kappa`$ so that straight parts don't run away.

## 2. The arm, worked backwards

Two levers of length $`a`$ turn on fixed pivots, and two rods of length $`b`$ join their ends to the pen: a five-bar linkage. For a pen position at distance $`L`$ and bearing $`\beta`$ from a pivot, the law of cosines gives the lever's angle in [`ik`](linkage.py#L10-L16):

```math
\theta=\beta\pm\arccos\frac{a^2+L^2-b^2}{2aL}
```

The sign picks which way the elbow bends.

## 3. The cams

A roller on each lever rests against its cam. Stand on the turning cam and watch the roller: it goes once round, in and out. With $`\mathbf q(t)`$ the roller's centre in the room, $`\mathbf C`$ the shaft, and $`t`$ counted in turns ([`pitch`](linkage.py#L19-L23)):

```math
\mathbf c(t)=R(-2\pi t)\,\big(\mathbf q(t)-\mathbf C\big)
```

The metal ends one roller radius, 1.8 mm, inside that curve ([`cam_outline`](linkage.py#L71-L77)).

Not every cam works. If its edge pushes too much sideways on the roller, it jams. If a hollow is tighter than the roller, the roller can't reach the bottom. With $`\mathbf n`$ the cam's normal and $`\mathbf m`$ the way the roller can move, the pressure angle is

```math
\mu=\arccos\left|\mathbf n\cdot\mathbf m\right|
```

The main block of `linkage.py` tries 6,000 machines at random, the later ones close to the best so far, scoring pressure angle, curvature and size. The winner is in `link.json`.

**Read the last line it prints.** The search scores a cam's curves, and that doesn't promise the cut cam will carry its roller all the way round. Of four searches run while writing this page, two gave a pen error of about 0.002 mm and two gave about 10 mm. Try another seed until the error is small.

## 4. Gears

Gear teeth are involutes, the path of the end of a string unwound from a circle. Any two that touch keep an exactly steady ratio. At pressure angle $`\alpha`$ a tooth's half-width follows from

```math
\mathrm{inv}\,\alpha=\tan\alpha-\alpha
```

See [`involute`](../common/core.py#L340-L369). The worm is made to suit the wheel.

## Checked

[`forward`](linkage.py#L80-L109) takes only the finished cam outline and finds where the roller must rest. [`fk`](linkage.py#L112-L120) then finds the pen. Run that way, the pen stays within 0.0016 mm of the drawn word while writing, and within 0.0001 mm at a typical point.

## Change it

Write another word: change `STROKES` in [hand.py](hand.py), then run `python3 writer/linkage.py 2` (the number is the seed) and copy `link_2.json` over `link.json` if its error is small.

## What is real and what isn't

The machine would work. The ink is a raised film laid along the path. It dries, but it isn't a fluid.

[All fourteen](../README.md)
