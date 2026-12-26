# Sewing close-up

![Sewing close-up: frame 231](lock.jpg)

**One lockstitch, slowed down to eighteen seconds.**

**Status:** the simulation, the shot and test stills are done. The full clip hasn't been rendered. The same threads and machine make the [wider shot](../stitch/README.md).

```bash
python3 render.py lock 231      # from the white-table folder
```

The threads are worked out once and saved in `two.npz`, which is included. To make it again:

```bash
python3 lock/thread_sim.py      # the threads through one stitch, 24 seconds
python3 lock/clasp.py           # the shape of a finished lock
python3 lock/keep.py            # smooths them a little in time and writes two.npz
```

## 1. The machine

One shaft angle $`\varphi`$, counted in turns, drives everything.

| Part | Moves as |
|---|---|
| Needle point | $`z=z_0+15.6\,(1+\cos2\pi\varphi)`$, a crank |
| Hook | $`4\pi(\varphi-0.58)`$, twice the speed of the shaft |
| Cloth | 3.6 mm a stitch, only while the needle is clear of it |

The hook meets the needle at $`\varphi=0.58`$, just after the needle has turned back up. That is when the thread behind it bows out into a loop.

## 2. The threads

A thread under tension takes the shortest way round whatever is in its path. There is no need for speeds or masses. At each tiny turn of the shaft the machine moves, then both threads pull tight until they can't, 200 rounds a step. A round in [`step`](thread_sim.py#L329-L384) is:

1. **Shorten.** Pull each point towards the straight line between the points 24 either side, then 8, 3 and 1 ([`tight`](thread_sim.py#L97-L107)). Wide steps move slack along the whole thread quickly and narrow ones smooth it.
2. **Keep the length.** Move the ends of each segment until it is no longer than its share ([`pull`](thread_sim.py#L61-L82)).
3. **Stiffen.** A little resistance to bending, so that the loop opens round and not as a fold ([`bend`](thread_sim.py#L86-L93)).
4. **Push out.** Any point inside the needle, plate, hook or bobbin case goes to the nearest place outside it ([`machine`](thread_sim.py#L126-L234)). The parts are formulas, so this is exact.
5. **Keep the threads apart.** Closest points of every pair of segments, as in [Velcro](../velcro/README.md) ([`touch`](thread_sim.py#L238-L303)).

**The rule that makes it work:** no point may move more than 0.10 mm in a round, and once they are pulling tight no more than 0.03 mm in twenty ([`slow`](thread_sim.py#L111-L122)). A thread is 0.40 mm thick, so it can't jump over another. Whether two threads are linked can then never change by accident. The lock is found, not drawn: the orange loop catches the teal thread on its way up, and they pull tight against each other inside the cloth.

## 3. A hook with nothing in the middle

The loop has to pass right round the bobbin case, so nothing can hold the case from outside and no shaft can cross the loop's path. Here the hook is an open ring, turned from its rim by two small gears.

The ring has a gap of about 131°, so one gear would lose its grip once a turn. With gears at 91° and 269° at least one is always in mesh. Teeth: 61 on the ring's full circle and 14 on each gear, module 0.45, all true involutes (see the [writing machine](../writer/README.md)).

## 4. Thread that looks like thread

[`spun`](lock_shot.py#L230-L256) twists three plies round the simulated line. Each is a helix in a frame carried along the thread without twist ([`frames`](lock_shot.py#L219-L227)), and each is many fine fibres.

## Checked

The two threads never cross through each other, and at least one gear is in mesh at every angle of the ring.

## What is real and what isn't

The lock comes out of the simulation. A real hook is a cup on a shaft, opened here so that you can see. The lever that feeds and tightens the thread is out of frame, and its pull is set by a curve.

[All fourteen](../README.md)
