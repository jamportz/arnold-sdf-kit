# Melting ice

![Melting ice: frame 60](ice.jpg)

**An ice cube melts until it can't hold up the key inside it.**

**Status:** the simulation, the shot and test stills are done. The full clip hasn't been rendered.

```bash
python3 ice/ice_sim.py 230 96       # melts the cube and spreads the puddle: about 2 GB in ice/f
python3 ice/ice_shot.py film        # keeps what the clip needs: 150 MB in ice/film
python3 render.py ice 60
```

## 1. Heat, then melting

Heat crosses still air to the ice. The ice stays at its melting point, and the air changes so much faster than the ice that at any moment it has settled:

```math
\nabla^2T=0,\qquad T=0\ \text{on the ice},\qquad T=1\ \text{far away}
```

The surface then retreats as fast as heat arrives. This is the Stefan condition:

```math
v=\frac{k}{\rho L}\,\frac{\partial T}{\partial n}
```

The film is a time-lapse, so the constant in front is set to 1 and only the shape matters. Corners melt first because heat reaches them from more sides. Nobody rounded them.

[melt.c](melt.c) keeps the ice as a signed distance $`\phi`$ on a grid, which is what lets it change shape freely:

```math
\frac{\partial\phi}{\partial t}=v\,|\nabla\phi|
```

- [`solve`](melt.c#L95-L138) relaxes the heat equation, red cells then black. Next to the ice it uses the true distance to the surface, not a whole cell, or the ice would melt in steps.
- [`reinit`](melt.c#L50-L87) keeps $`|\nabla\phi|=1`$ near the surface, so that $`\phi`$ goes on being a distance.

## 2. The puddle

A puddle is gravity against surface tension. For gentle slopes its height obeys

```math
\nabla^2h-\frac{h}{L^2}=-p,\qquad L=\sqrt{\frac{\sigma}{\rho g}}=2.72\ \mathrm{mm}
```

$`p`$ is one unknown for the whole puddle, fixed by how much water there is. The equation is linear, so [puddle.c](puddle.c) solves it once for $`p=1`$, once for the lift where water climbs the ice, and picks the $`p`$ that gives the right volume.

The edge stays put until it is too steep to hold. Where the slope passes what the table allows, it creeps out. What the table allows varies from place to place, which is why the puddle isn't round.

## 3. The fall

At each step [`when`](topple.py#L45-L62) finds the centre of mass of ice and brass together. Once it is past the edge of the foot they stand on, nothing can stop it. That happens with 10.9% of the ice left. They then turn about that edge as one body, in [`fall`](topple.py#L65-L111):

```math
J\,\ddot\theta=Mg\,x(\theta)
```

$`J`$ is the moment of inertia about the edge and $`x`$ how far the centre of mass hangs past it. The fall takes 0.24 s and is shown five times slower.

## 4. The splash

What lands pushes water aside. In a film of water of depth $`d`$, [`step`](topple.py#L120-L150) moves the height $`\eta`$ of the disturbance:

```math
\frac{\partial^2\eta}{\partial t^2}=gd\,\nabla^2\eta-\frac{\sigma d}{\rho}\nabla^4\eta-\gamma\frac{\partial\eta}{\partial t}+\nu\nabla^2\frac{\partial\eta}{\partial t}
```

The fourth-order term makes short ripples run ahead of long ones, as they do in a real puddle.

## Checked

The puddle holds the volume of ice that has melted, to within 0.4%.

## A fault worth knowing about

The ice was once built inside out. Light bent the wrong way and the key vanished. A closed mesh with outward faces has positive volume, so check the sign.

## What is real and what isn't

The ice melts 3.2 times faster in the bottom 3 mm, so that it undercuts and topples. The bubbles were scattered by rule, not frozen in.

[All fourteen](../README.md)
