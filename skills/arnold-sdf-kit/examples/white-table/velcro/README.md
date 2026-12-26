# Velcro

![Velcro: frame 127](velcro.jpg)

**Five millimetres across: the hooks catch, bend and let go.**

**Status:** the simulation and the shot are done. The full clip is part rendered.

```bash
python3 velcro/velcro_sim.py n=250 T=12.75      # writes velcro/run.npz, 56 MB, in a minute or two
python3 render.py velcro 127
```

43 nylon hooks, 0.19 mm thick, and 250 loops of fibre, 0.04 mm thick. Nothing decides in advance which loop is caught.

## 1. A rod that can bend and twist

A thread that only resists stretching crumples like a chain. To behave like nylon it must resist bending and twisting too, and for that each segment needs to know which way it is turned. So a rod is a row of points $`\mathbf p_i`$ with a unit quaternion $`q_i`$ on each segment (Kugelstadt and Schömer's position-based Cosserat rods). Two rules hold it together.

**Length and direction.** The segment must point along its own frame's third axis:

```math
\mathbf C_s=\frac{\mathbf p_{i+1}-\mathbf p_i}{l_i}-\mathbf d_3(q_i)=\mathbf 0
```

**Bend and twist.** The turn from one frame to the next must match the turn it had at rest, $`\boldsymbol\Omega^0_i`$:

```math
\mathbf C_b=\mathrm{Im}\!\left(\bar q_i\,q_{i+1}\right)-\boldsymbol\Omega^0_i=\mathbf 0
```

[`rod`](rods.c#L40-L88) sweeps along the rod and moves points and frames just enough to meet each rule, shared out by inverse mass. A hook is the same rod as a loop, with a curved rest shape and a stiffer bend.

$`q`$ and $`-q`$ are the same turn, so the code compares $`\boldsymbol\Omega`$ with both signs of the rest value and takes the nearer. Leave that out and a rod can suddenly spin round.

## 2. Touching

Every segment of a loop is tested against every segment of a hook. The closest points at $`s`$ and $`t`$ along them come from two linear equations, clamped to the ends. If the gap $`d`$ is less than the two radii $`r`$, both are pushed apart along the line between them:

```math
\lambda=\frac{r-d}{w_a+w_b},\qquad w_a=(1-s)^2w_i+s^2w_{i+1}
```

and $`w_b`$ likewise. **Friction** then takes back the sideways slide since the last step, but never more than $`\mu(r-d)`$ with $`\mu=0.30`$. That is Coulomb's law with the push measured as a distance. It is what lets a loop hold on the shoulder of a hook, then slip.

A frame of film takes 160 of these steps, so that thin fibres don't pass through each other between steps.

## 3. The peel

The upper tape is flat ahead of the peel, follows an arc of radius 3.2 mm, then runs straight at 1.25 radians. It is the same length along the curve, so nothing stretches. [`plan`](velcro_sim.py#L253-L260) moves it: down, up a little so the loops catch, then peel.

## 4. Drawing it

[`tubes`](velcro_shot.py#L35-L85) sweeps a circle along each strand, using a frame carried forward without twist. At each step the old side vector loses its part along the new direction and is made unit length again:

```math
\mathbf u_{i+1}=\frac{\mathbf u_i-(\mathbf u_i\cdot\mathbf t_{i+1})\,\mathbf t_{i+1}}{\left|\,\cdot\,\right|}
```

The woven tapes behind are fibres drawn as curves.

## Checked

A loop never sank more than 0.04 mm into a hook.

## What is real and what isn't

Hooks, loops and friction are solved. Loops don't collide with each other, and the front of the tape is cut open and thinned so that you can see in.

[All fourteen](../README.md)
