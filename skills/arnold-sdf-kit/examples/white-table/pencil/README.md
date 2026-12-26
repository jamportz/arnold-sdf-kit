# Pencil sharpener

![Pencil sharpener: frame 111](pencil.jpg)

**A shaving peels off with the pencil's own painted, scalloped edge.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/pencil.webp)](https://jamportz.github.io/arnold-sdf-kit/video/pencil.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/pencil.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py pencil 111      # from the white-table folder
```

## 1. A shaving is a cone, unrolled

Paper bends but doesn't stretch, and nor does a thin shaving. Surfaces that can be flattened without stretching are called developable. A cone is one: slit it and it opens into a flat fan.

A sharpened pencil is a cone of half-angle $`\alpha=11.5^\circ`$. Each straight line on it runs from the tip along a direction $`\mathbf D`$. As the strip leaves the blade those lines stay straight and only their directions change:

```math
\mathbf X(s,\psi)=\mathbf A+s\,\mathbf D(\psi),\qquad|\mathbf D|=1
```

If $`\mathbf D`$ moves at unit speed, distances on the strip are $`ds^2+s^2d\psi^2`$ **whatever path $`\mathbf D`$ takes on the unit sphere**. That is exactly the flat fan, with $`\psi=\theta\sin\alpha`$ when the pencil has turned by $`\theta`$. So any curve on the sphere gives a shaving that hasn't stretched. Choosing the curl means choosing that curve.

## 2. Steering the curl

A curve on a sphere is steered by its geodesic curvature $`\kappa_g`$, how hard it turns to the side. [`frame`](pencil_shot.py#L48-L71) walks

```math
\mathbf D'=\mathbf T,\qquad\mathbf T'=-\mathbf D+\kappa_g\,\mathbf D\times\mathbf T
```

Constant $`\kappa_g=\cot\beta`$ gives a cone of half-angle $`\beta`$. The shaving starts at $`\beta=33^\circ`$, looser than the pencil, and tightens.

## 3. Why it can't cut into itself

The first version curled down through the metal, by up to 6 mm. The cure is an old theorem. Where a curve's curvature only ever grows, its osculating circles sit one inside the next (Kneser), so the curve can never cross itself. In [`shaving`](pencil_shot.py#L83-L117) the curvature is a running total of a positive number:

```math
\kappa_g(\psi)=\cot33^\circ+0.30\int_0^{\psi}g\,d\psi',\qquad g>0
```

Noise in $`g`$ makes the curl uneven, and since $`g`$ stays positive the curl still only tightens.

## 4. The scallops

Nobody modelled them. They are where a cone meets a six-sided pencil. If $`R(\theta)`$ is the distance from the axis to the outside ([`rhex`](pencil_shot.py#L26-L36)), the strip ends at

```math
s_1(\theta)=\frac{R(\theta)}{\sin\alpha}
```

Each point remembers where it was in the pencil, in an array called `pref`. Paint, wood grain and lead are one solid pattern read at that place, so they run on from pencil to shaving.

## Checked

Along its length the strip matches the flat skin to within 0.2% at a typical point.

## Change it

- Tighter curls: raise `KGR`. Looser at the start: raise the 33.
- A round pencil: make `rhex` return a constant. The scallops go.

## What is real and what isn't

The unrolling is exact. The curl is a chosen curve, not a solve for how wood splits and springs, and the small ripples are added on top.

[All fourteen](../README.md)
