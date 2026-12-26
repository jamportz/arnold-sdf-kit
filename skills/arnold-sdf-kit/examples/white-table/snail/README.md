# Snail

![Snail: frame 111](snail.jpg)

**A garden snail crosses the table and leaves a wet trail.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/snail.webp)](https://jamportz.github.io/arnold-sdf-kit/video/snail.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/snail.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py snail 111      # from the white-table folder
```

## 1. One rule makes the shell

A snail adds shell only at the mouth, always in the same proportion. So every turn is the same shape, larger by the same factor $`W`$. A point of the tube at turn angle $`\theta`$ and angle $`a`$ round the tube is

```math
\mathbf X(\theta,a)=r_0\,W^{\theta/2\pi}\begin{pmatrix}x(a)\cos\theta\\-x(a)\sin\theta\\z(a)\end{pmatrix},\qquad W=2.02
```

where $`(x(a),z(a))`$ is the tube's outline, set off from the axis. That is a logarithmic spiral. See [`helico`](snail_shot.py#L231-L237).

The minus sign makes it right-handed, as nearly all garden snails are. Without it you have a rarity.

**The mouth** is where a slanting plane cuts the tube. Growth lines are old mouths, so [`shell_`](snail_shot.py#L244-L303) shifts each older line by the shape of the mouth. That is why they sweep back over the shell.

## 2. The body

[`body_sdf`](snail_shot.py#L38-L78) is a distance function: a foot, a skirt, a back, a neck and two pairs of tentacles, joined by smooth minimums of 0.5 to 3.2 mm, then meshed by marching cubes.

**The skin** is raised cells with grooves between. Take the distances $`F_1`$ and $`F_2`$ to the nearest and second nearest of scattered points ([`worley`](snail_shot.py#L81-L92)). Their difference is zero exactly half way between two points, so

```math
\text{groove}=F_2-F_1
```

draws the lines between cells without ever working out a cell.

## 3. How it moves

A snail's foot sends waves forwards. [`warp`](snail_shot.py#L148-L197) bends the body by a wave of length 5.2 mm:

```math
u(x,t)=A\,\sin2\pi\left(\frac{x}{5.2}-1.15\,t\right)
```

It crosses the table at 2.55 mm a second, brisk but possible for a snail. The trail is a thin wet film laid where the foot has been.

## What is real and what isn't

The shell is exact. The body is bent and stretched by formula: there are no muscles, and the waves don't push it along.

[All fourteen](../README.md)
