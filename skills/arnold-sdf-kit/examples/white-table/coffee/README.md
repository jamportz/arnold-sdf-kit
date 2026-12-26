# Iced coffee

![Iced coffee: frame 101](coffee.jpg)

**Cold milk falls through iced coffee, in a wet glass.**

**Status: unfinished.** The simulation, glass, ice and dew are done. The milk still renders too dark. The picture comes from an earlier try at the lighting and coffee colour, which looks better than what the code here gives today. It is here for the fluid and for the nesting.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/coffee.webp)](https://jamportz.github.io/arnold-sdf-kit/video/coffee.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/coffee.mp4): a small, rough test of the motion, in the same light as the picture.
<!-- /video -->

```bash
python3 coffee/pour.py 0.5 coffee/run      # the milk: 780 MB of frames, about 4 minutes on 16 cores
python3 render.py coffee 101
```

`1.0` in place of `0.5` is quick and rough.

## 1. One liquid falling through another

Milk is slightly heavier than coffee, so it only matters how much milk each place holds, $`c`$ from 0 to 1. That is the Boussinesq approximation: the difference in weight drives the flow, and the difference in mass is ignored everywhere else.

```math
\frac{\partial\mathbf u}{\partial t}+(\mathbf u\cdot\nabla)\mathbf u=-\nabla p+\nu\nabla^2\mathbf u-g'c\,\hat{\mathbf z},\qquad \nabla\cdot\mathbf u=0,\qquad \frac{\partial c}{\partial t}+\mathbf u\cdot\nabla c=0
```

$`g'=170\ \mathrm{mm/s^2}`$ is what is left of gravity after buoyancy and $`\nu=1.1\ \mathrm{mm^2/s}`$. The ice doesn't move. It is a mask of solid cells, made in [`masks`](pour.py#L45-L61).

## 2. Keeping the wisps sharp

Carrying a field along by looking up where it came from blurs it a little each time. After hundreds of steps the wisps are gone. [`carry`](milk.c#L115-L155) measures the blur and takes it off (MacCormack):

```math
\tilde c=A(c),\qquad \bar c=A^{-1}(\tilde c),\qquad c_{\text{new}}=\tilde c+\tfrac12\,(c-\bar c)
```

$`A`$ carries the field forward and $`A^{-1}`$ carries it back again. Whatever the round trip changed is twice the error of one trip. If the corrected value falls outside the values it came from, it is dropped, so nothing rings.

The milk sits on cells half the size of the velocity cells: eight times the detail in what you see, for little more work in the solve. [`project`](milk.c#L309-L456) then keeps the flow free of divergence, with conjugate gradients and multigrid.

## 3. Clear things inside clear things

| Material | `specular_ior` | `dielectric_priority` |
|---|---|---|
| Glass | 1.52 | 6 |
| Ice | 1.31 | 4 |
| Drops on the glass | 1.333 | 3 |
| Coffee | 1.345 | 2 |

They are set in [`scene`](coffee_shot.py#L285-L485). Each shape reaches a little into its neighbour, and the higher number wins where they overlap. The air bubbles in the ice are faces turned inwards in the same mesh. [Nested glass](../../../recipes/nested-glass/README.md) explains the idea on its own.

Coffee takes its colour from depth, by Beer and Lambert's law: after a distance $`d`$, white light is $`C^{\,d/d_0}`$, where $`C`$ is `transmission_color` and $`d_0`$ is `transmission_depth`.

## 4. The milk as light sees it

Thick milk scatters light thousands of times, which is slow to trace. So the shot splits it. Where $`c`$ passes 0.27, [`curds`](coffee_shot.py#L134-L151) wraps it in a surface with subsurface scattering. The thin wisps outside that stay a true volume.

## Checked

Once the pouring stops, the amount of milk stays the same to within 0.3%.

## What is real and what isn't

The milk in the glass is solved. The stream in the air is a wavering tube, the ice is still, and the drops on the glass don't run.

[All fourteen](../README.md)
