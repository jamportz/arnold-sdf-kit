# Hooks and loops

![Hooks and loops: frame 121](hooks.jpg)

**Two strips of fastener tape are pulled apart.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/hooks.webp)](https://jamportz.github.io/arnold-sdf-kit/video/hooks.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/hooks.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py hooks 121      # from the white-table folder
```

731 hooks and 14,927 fibres. [Velcro](../velcro/README.md) solves every contact for a few dozen hooks. This is the cheap way to do hundreds: each hook is a small sum of its own, and they don't affect each other.

## 1. A hook is a bent spring

Fix a thin rod at its foot and pull at a point $`C`$ near its tip with a force $`\mathbf F`$. The bending moment at a point $`P`$ is force times lever arm, and the rod's curvature changes in proportion (Euler and Bernoulli's elastica):

```math
\kappa(s)=\kappa_0(s)+\frac{M(s)}{EI},\qquad M(s)=\big(\mathbf r_C-\mathbf r(s)\big)\times\mathbf F
```

$`\kappa_0`$ is its curvature at rest: a straight stem, then a bend of radius 0.415. Add up curvature to get the angle, and add up the angle to get the shape. But the shape decides the lever arm, so it goes round in a circle. [`shape`](hooks_shot.py#L77-L91) goes round twelve times, each time taking 60% of the old answer and 40% of the new, and settles to within a thousandth of a millimetre. Taking all of the new one makes it swing back and forth.

NumPy does every hook at once.

## 2. Catching and letting go

588 hooks have caught a loop. A loop is a string: slack until its length passes $`l_0`$, then a spring.

```math
F=k\max(L-l_0,\,0)
```

[`history`](hooks_shot.py#L113-L148) walks through time. The tape lifts, $`L`$ grows, the hook opens, and when $`F`$ passes that hook's own limit the loop slips off. 423 let go during the clip, each at its own moment, because the limits and lengths vary.

A freed hook rings, in [`forces`](hooks_shot.py#L151-L162):

```math
\mathbf F(t)=\mathbf F_r\,e^{-t/0.13}\cos(2\pi f t),\qquad f\approx 6.5\text{ to }9\ \mathrm{Hz}
```

## 3. The tape

Behind the peel the tape turns upwards by an angle that grows with the distance $`d`$ along it:

```math
\psi(d)=104^\circ\left(1-e^{-(d/6.2)^{1.55}}\right)
```

[`tape`](hooks_shot.py#L36-L39) adds up $`\cos\psi`$ and $`\sin\psi`$ to get its shape. Building a curve from its angle keeps its length right, whatever the angle does.

## What is real and what isn't

Hooks bend properly and loops pull on them. Loops don't collide with each other, and the rest of the pile rides on the tape.

[All fourteen](../README.md)
