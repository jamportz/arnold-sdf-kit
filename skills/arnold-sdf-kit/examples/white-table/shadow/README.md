# Shadow sculpture

![Shadow sculpture: frame 201](shadow.jpg)

**One tangle of wire casts a horse, then a face, then a word.**

**Status:** the shot and test stills are done, and a first version of the clip was rendered with softer light.

<!-- video -->
[![The clip, moving](https://raw.githubusercontent.com/jamportz/arnold-sdf-kit/main/docs/video/shadow.webp)](https://jamportz.github.io/arnold-sdf-kit/video/shadow.mp4)

[Play the video](https://jamportz.github.io/arnold-sdf-kit/video/shadow.mp4): a first version, with softer light than the picture above.
<!-- /video -->

```bash
python3 render.py shadow 201      # from the white-table folder
```

The wire is included in `wire.npy`. To make it again:

```bash
python3 shadow/shadow_opt.py 1 2000     # searches for sizes and places; the best goes to opt_1.json, copy it to hull.json
python3 shadow/shadow_tour.py           # picks the points and threads the wire
python3 shadow/shadow_finish.py         # smooths it, and keeps it from crossing itself
```

## 1. From sculpture to shadow

A small lamp at $`\mathbf L`$ throws the shadow of a point $`\mathbf P`$ on to a card at $`y=150`$. The shadow is where the line from the lamp through the point meets the card ([`cast`](shadow_hull.py#L15-L22)):

```math
\mathbf Q=\mathbf L+\frac{150-L_y}{P_y-L_y}\,(\mathbf P-\mathbf L)
```

The sculpture turns by 42° between pictures.

## 2. The space that all three share

Take a point. If its shadow falls inside the horse, and inside the face once turned, and inside the word once turned again, wire may go there without spoiling any picture. All such points together are the *visual hull*:

```math
H=\left\{\mathbf P:\ \mathbf Q_i(\mathbf P)\in S_i\ \text{ for } i=1,2,3\right\}
```

[`hull`](shadow_wire.py#L23-L42) tests a grid of 0.8 mm cells. Not every three pictures can be done: some parts of one may have no point that suits the other two. [shadow_opt.py](shadow_opt.py) tries sizes, positions and mirror images, and keeps what covers the most.

## 3. Fewest points

Filling the hull with wire would work, and look like a lump. To see through it, use as little as possible. Each picture is cut into small cells, finer along its outline because that is what people read. Now choose the fewest points that between them darken every cell: the set cover problem. Finding the true fewest is far too slow, so [`cover`](shadow_tour.py#L17-L33) is greedy. It first takes points that darken a new cell in all three pictures, then two, then one, tries 24 random orders and keeps the smallest set.

## 4. One wire through them all

Joining the points by the shortest route is the travelling salesman problem, with a twist: wire that leaves the hull spoils a picture. So [`cost`](shadow_tour.py#L52-L54) charges for the length and seven times over for the part outside.

[`tour`](shadow_tour.py#L58-L78) starts by always going to the cheapest point next. [`improve`](shadow_tour.py#L82-L147) then makes two kinds of change while they help:

- **2-opt:** cut the route in two places and turn the middle round.
- **Or-opt:** lift one point out and put it between two others.

Where a jump would still leave the hull, [`route`](shadow_wire.py#L45-L68) finds a way round inside it, or the wire is cut.

## Checked

4.76 m of wire in 13 pieces. Its shadow covers 64 to 70% of each picture, which reads as full, and spills over at most 4% outside.

## Change it

Other pictures: replace the three in `ims` at the top of `shadow_opt.py`. Bold, simple shapes work best.

## What is real and what isn't

The shadows are ordinary Arnold shadows from one small lamp. Nothing is projected. The horse is the sample outline in scikit-image and the word is set in Pacifico.

[All fourteen](../README.md)
