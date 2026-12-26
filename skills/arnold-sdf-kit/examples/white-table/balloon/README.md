# Water balloon

![Water balloon: frame 37](balloon.jpg)

**A pin goes in, and the rubber is gone before the water has begun to fall.**

**Status:** the simulation, the shot and test stills are done. The full clip hasn't been rendered.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/balloon.webp)](https://jamportz.github.io/arnold-sdf-kit/video/balloon.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/balloon.mp4): a small, rough test of the motion.
<!-- /video -->

```bash
python3 balloon/water.py 0.75 balloon/run      # the water: 333 MB of frames, and best on 16 cores or more
python3 render.py balloon 37
```

Try `2.0` in place of `0.75` first. It is rougher and very much quicker.

## 1. The shape at rest

Rubber pulls equally in every direction with tension $`\tau`$. Water pressure grows with depth $`z`$ below the top. Balance at each point of the skin gives the Young–Laplace equation:

```math
\tau\,(\kappa_1+\kappa_2) = p_0 + \rho g z
```

Follow the outline from the top, with $`s`$ the distance along it and $`\theta`$ the angle of its slope. The two curvatures are $`d\theta/ds`$ and $`\sin\theta/r`$, so [`profile`](water.py#L29-L42) walks:

```math
\frac{dr}{ds}=\cos\theta,\qquad \frac{dz}{ds}=\sin\theta,\qquad \frac{d\theta}{ds}=\frac{2}{b}+\frac{z}{\ell^2}-\frac{\sin\theta}{r}
```

$`b = 48`$ mm is the radius of curvature at the top and $`\ell^2 = \tau/\rho g = 5709\ \mathrm{mm^2}`$. It stops when $`\theta`$ reaches 180°, which is where the skin meets the table. The sag comes out of the sum.

## 2. The water

[flip.c](flip.c) carries 6.4 million particles through a grid of 0.75 mm cells. Particles keep the detail and the grid keeps the volume. One [`step`](flip.c#L501-L622) does this:

1. Spread the particles' speeds on to the faces of the cells.
2. Build a distance $`\phi`$ to the surface from the particles near each cell ([`surface`](flip.c#L139-L192), after Zhu and Bridson).
3. Add gravity, then find the pressure that makes the flow keep its volume.
4. Give the *change* in grid speed back to the particles (FLIP), with a small share of the smooth grid speed (PIC) to calm the noise.
5. Move the particles.

Step 3 is a Poisson equation:

```math
\nabla\cdot\left(\frac{\Delta t}{\rho}\nabla p\right)=\nabla\cdot\mathbf{u}^*,\qquad p = \sigma\kappa\ \text{ on the surface},\qquad \kappa=\nabla\cdot\frac{\nabla\phi}{|\nabla\phi|}
```

The surface seldom falls on a cell's centre. If it crosses between a wet cell $`i`$ and a dry one $`j`$, it lies a fraction $`\theta=\phi_i/(\phi_i-\phi_j)`$ of the way along, and the pressure slope there is $`(\sigma\kappa-p_i)/(\theta h)`$. This is the ghost fluid method. Without it the water has stair steps. $`\theta`$ is kept above 0.12 so that the slope can't blow up. [`solve`](flip.c#L304-L474) uses conjugate gradients, helped by a multigrid cycle ([`cyc`](flip.c#L256-L296)).

Surface tension limits the time step, because the shortest ripple the grid can hold must not cross a cell in one step:

```math
\Delta t \lesssim \sqrt{\frac{\rho h^3}{4\pi\sigma}}
```

## 3. The rubber

The slack runs round the balloon at 62 mm a millisecond. Behind it the rubber shrinks to $`1/3.4`$ of its stretched length. Rubber hardly changes volume, so shrinking both ways by $`q`$ makes it $`1/q^2`$ thicker, which is why the scraps are dark. See [`pose`](balloon_shot.py#L116-L167) and [`letgo`](balloon_shot.py#L299-L303).

It leaves ripples behind. [`ripples`](balloon_shot.py#L363-L387) adds 54 waves, each running at the speed real water gives its length:

```math
\omega^2 = gk + \frac{\sigma}{\rho}k^3,\qquad \text{fading as } e^{-2\nu k^2 t}
```

## 4. The light on the table

**This part isn't Arnold.** Light focused by water is slow to find by tracing back from the camera. [photon.c](photon.c) goes the other way, from the lamp through the water to the table, and [`glow`](balloon_shot.py#L492-L536) lays the result on the table as a picture. Everything else in the frame is Arnold's.

Each ray steps through the distance field and at the surface either reflects or bends. With $`\eta=n_1/n_2`$ and $`c=-\mathbf{d}\cdot\mathbf{n}`$:

```math
\mathbf{d}' = \eta\,\mathbf{d} + \left(\eta c-\sqrt{1-\eta^2(1-c^2)}\right)\mathbf{n}
```

If the root is of a negative number, all the light reflects. Otherwise it reflects with chance $`F=\tfrac12(r_s^2+r_p^2)`$, the Fresnel average over both polarisations. Rays that pass through rubber go into a second, red picture.

## 5. Time

The film opens at 2.3 ms of balloon to a second and ends at 25 ms to a second. [`when`](water.py#L68-L72) adds that rate up over film time.

## Checked

The solver held the water's volume to within 0.7% for the first 125 ms. After that some runs out of the box.

## What is real and what isn't

The water is solved. The rubber, its tear and the mist follow formulas, and the water feels one push from the skin as it leaves and nothing after.

[All fourteen](../README.md)
