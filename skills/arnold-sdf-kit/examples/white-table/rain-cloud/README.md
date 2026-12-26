# Rain cloud

![Rain cloud: frame 150](rain-cloud.jpg)

**A cloud the size of a loaf rains into a glass of water.**

**Status:** the shot and test stills are done. The full clip hasn't been rendered.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/rain-cloud.webp)](https://jamportz.github.io/arnold-sdf-kit/video/rain-cloud.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/rain-cloud.mp4): a small, rough test of the motion.
<!-- /video -->

```bash
python3 render.py rain-cloud 150      # from the white-table folder
```

## 1. Heaping up a cloud

A cumulus is lumps on lumps on lumps. [cloud.c](cloud.c) builds a distance to its surface, then turns that into density.

**Big lumps.** 54 balls from [`balls`](puff.py#L22-L57), joined by a smooth minimum:

```math
\min_k(a,b)=\min(a,b)-\frac{\max(k-|a-b|,0)^2}{4k},\qquad k=6\ \mathrm{mm}
```

**Small lumps.** Scatter points, and let $`w(\mathbf x)`$ be the distance to the nearest (Worley noise, [`cells`](cloud.c#L15-L32)). Then $`1-w`$ is a field of round bumps. Four sizes are added, each 2.23 times finer and 0.52 times as strong:

```math
B(\mathbf x)=\frac{\sum_{i=0}^{3}0.52^i\left(1-w(2.23^i\,\mathbf x/21)\right)}{\sum_{i=0}^{3}0.52^i}
```

**Density.** With $`d`$ the distance to the balls and $`W`$ a little Perlin noise for torn edges, the surface moves to $`s=d-27\,u\,(B-0.42)+W`$. Density rises smoothly from 0 at $`s=0`$ over a few millimetres. $`u`$ is 1 near the top and falls to 0.55 at the base, so heaps stand up above and the underside is flat and ragged.

[`grid`](puff.py#L60-L76) fills 12 million cells of 0.62 mm.

## 2. Why clouds are white

A water droplet scatters light and absorbs almost none. This cloud's scattering is 0.55 per mm at its thickest, so light goes about 2 mm between turns and leaves only after many of them. Each turn follows Henyey and Greenstein's formula:

```math
p(\cos\theta)=\frac{1}{4\pi}\,\frac{1-g^2}{\left(1+g^2-2g\cos\theta\right)^{3/2}},\qquad g=0.45
```

Stop after a few turns and the cloud goes grey, because the light that needed more has been thrown away. A separate count of 1.5 million random walks showed 86% of the light is out within thirty scatterings. So `GI_volume_depth` is 30. **If a cloud looks grey and flat, look at this number first.**

## 3. Rings in the glass

Each drop pushes the surface down where it lands. [`waves`](cloud_shot.py#L50-L85) carries the height $`h`$ of the water on 170 × 170 cells, 480 steps a second:

```math
\frac{\partial^2 h}{\partial t^2}=c^2\nabla^2h-\gamma\frac{\partial h}{\partial t}-kh+\nu\nabla^2\frac{\partial h}{\partial t}
```

with $`c=52`$ mm/s. Cells outside the glass copy the height of the cell inside, so waves bounce off the wall. The $`\nu`$ term kills the shortest ripples first, as real water does.

Rain falls four times slower than life, so gravity is $`9810/4^2`$ mm/s². Slowing time by $`n`$ divides every acceleration by $`n^2`$.

## Change it

- Fluffier or smoother: the 27 and 0.42 in `cloud`.
- Another shape: the eight big balls in `balls`.
- Draw it quickly without Arnold: `python3 rain-cloud/puff.py`.

## What is real and what isn't

The ripples are solved. The cloud is shaped and stirred by rule, nothing condenses in it, and the splashes are thrown by formula.

[All fourteen](../README.md)
