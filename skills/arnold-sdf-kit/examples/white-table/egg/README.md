# Frying egg

![Frying egg: frame 200](egg.jpg)

**The white sets from the pan upwards while hot fat foams round it.**

**Status:** finished, 240 frames. Three files, each building on the one before: heat and timing in [egg_heat.py](egg_heat.py), the shape of the white in [egg_white.py](egg_white.py), and the fat, foam, dirt and materials in [egg_shot.py](egg_shot.py).

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/egg.webp)](https://jamportz.github.io/arnold-sdf-kit/video/egg.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/egg.mp4): the finished clip.
<!-- /video -->

```bash
python3 render.py egg 200      # from the white-table folder
```

## 1. Heat climbs through the white

The white is a few millimetres deep and many centimetres wide, so heat moves mostly upwards. Each spot is a one-dimensional column:

```math
\frac{\partial T}{\partial t} = \alpha\,\frac{\partial^2 T}{\partial z^2},\qquad \alpha = 0.142\ \mathrm{mm^2/s}
```

The pan is still warming when the egg lands, and the top loses heat to the air:

```math
T(0,t) = 40 + 64\left(1-e^{-t/21}\right),\qquad \left.\frac{\partial T}{\partial z}\right|_{z=h} = -\beta\,(T-30),\quad \beta = 0.0105\ \mathrm{mm^{-1}}
```

Temperatures are in °C and the egg starts at 14. [`column`](egg_heat.py#L28-L50) steps this explicitly on 26 points. That is only stable when $`\Delta t < \Delta z^2/2\alpha`$, so the step is $`0.30\,\Delta z^2/\alpha`$.

A column depends only on its depth $`h`$. So [`table`](egg_heat.py#L54-L67) solves 33 depths from 0.25 to 12 mm once, and every pixel of the white looks its answer up.

## 2. Setting can't be undone

Protein stays set after it cools, so the column keeps the hottest temperature each point has ever reached. How far it has set runs smoothly from 0 at 60 °C to 1 at 71 °C:

```math
s = \mathrm{smoothstep}\!\left(60,\,71,\ \max_{t'\le t} T(z,t')\right)
```

Three things you can see in a real pan follow without being asked for. The white clouds from underneath, the thin parts set first, and the deep part round the yolk stays clear longest.

## 3. Steam under the skin

The white is a height field $`h(x,y)`$ on a grid of 0.105 mm. A pocket of steam is a ball of radius $`R`$ under a film of thickness $`f`$. [`press`](egg_white.py#L256-L293) lifts the skin over it with a smooth maximum:

```math
m(a,b) = \max(a,b) + \frac{k}{6}\,e^3,\qquad e = \frac{\max(k-|a-b|,\,0)}{k}
```

Here $`a`$ is the ball's top, $`b`$ the old height and $`k`$ the width of the blend. The cube makes slope and curvature run on without a break, so no crease shows in a reflection. [`steam`](egg_white.py#L202-L252) decides which pockets exist now: while the white is runny they swell, burst and start again, and once it sets they are caught.

## 4. A white you can see into

Raw white is clear and set white is milky, and between the two you see one through the other. That takes two overlapping bodies:

| Body | `specular_ior` | `dielectric_priority` | |
|---|---|---|---|
| Set white, inside | 1.36 | 4 | Scatters light: subsurface, radius 2.5 mm |
| The whole white | 1.36 | 3 | Clear, slightly yellow with depth |
| Fat | 1.465 | 1 | Golden with depth |

The two whites share an index, so the boundary between them doesn't reflect. See [nested glass](../../../recipes/nested-glass/README.md) for how priorities work.

An earlier version stacked thin flat slices for the set part, and they showed as stair steps. One smooth body cured it.

## 5. Time

Four and a half minutes of cooking pass in ten seconds, fast at the end and slow when the white turns. [`cook_time`](egg_heat.py#L78-L79) maps film time to cooking time through a handful of points with a monotone cubic (PCHIP), which can't overshoot, so time never runs backwards.

## Change it

- A hotter pan: the 40 and 64 in `column`.
- A deeper or shallower white: `body` in `egg_white.py`.
- Turn the foam down: the counts in [`raft`](egg_shot.py#L192-L247).

## What is real and what isn't

The heat is solved. The bubbles, blisters and ripples in the fat are placed and timed by rule. There is no fluid simulation.

[All fourteen](../README.md)
