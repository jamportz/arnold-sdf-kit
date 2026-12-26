# Ladybird

![Ladybird: frame 121](ladybird.jpg)

**It climbs a pencil, opens its wing cases, unfolds its wings and goes.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/ladybird.webp)](https://jamportz.github.io/arnold-sdf-kit/video/ladybird.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/ladybird.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py ladybird 121      # from the white-table folder
```

## 1. A wing that folds like paper

A ladybird packs a long wing under a short case. This one has a crease along its length and two bent creases across it. Four creases meet where a cross fold meets the long one.

If the angles round such a corner let it fold flat, one number fixes the whole fold. The four fold angles come in two pairs, and the tangents of half those angles keep a constant ratio at every stage:

```math
\tan\frac{\rho_2}{2}=p\,\tan\frac{\rho_1}{2},\qquad |p|=5.10
```

`RATIO` in [ladybird_shot.py](ladybird_shot.py) is found by solving the corner once, at a fold of one radian, and it then holds everywhere. [`panels`](ladybird_shot.py#L288-L309) places the six flat panels as rigid pieces, so nothing stretches and the edges always meet.

Real creases are soft. [`fold`](ladybird_shot.py#L321-L337) moves each point of the wing by the average of the fold over a small disc round it.

## 2. Six feet that don't slide

Insects walk on alternating tripods: the front and back legs of one side with the middle leg of the other. Each foot is down for 60% of a cycle of 0.40 s.

Sliding feet are the usual fault in a walk made by formula. Here [`foothold`](ladybird_shot.py#L602-L609) works out *where a foot will be planted* once for each step, and the foot stays there in the world while the body moves over it. The place is found by moving a point down the slope of the pencil's distance function until it is on the surface:

```math
\mathbf x\leftarrow\mathbf x-d(\mathbf x)\,\nabla d(\mathbf x)
```

So feet land properly even where the hexagon turns into the cone. [`snap`](ladybird_shot.py#L475-L484) does this.

[`limb`](ladybird_shot.py#L640-L674) then bends each leg to reach, by the law of cosines again. If a foot is out of reach the leg straightens and stops.

## 3. The body

Ellipsoids joined by smooth minimum and maximum, meshed by marching cubes ([`sdf_mesh`](ladybird_shot.py#L22-L34)).

## Checked

Planted feet don't slide at all. The six panels meet exactly at every angle. Rounding the creases trims 8% off the wing's area once it is packed. A collision test over 121 frames found the wings cutting through their cases, and led to smaller folds and a shorter upstroke.

## What is real and what isn't

The crease pattern is simpler than a real ladybird's. The wingbeat and the flight path are formulas, with no aerodynamics. The first third of a millimetre of each wing root overlaps the hinge of its case.

[All fourteen](../README.md)
