# Sewing stitch

![Sewing stitch: frame 101](stitch.jpg)

**A lockstitch, cut open along the seam.**

**Status:** the shot is done and the full clip is part rendered.

```bash
python3 render.py stitch 101      # from the white-table folder
```

This is the [sewing close-up](../lock/README.md) from further back: the same threads, machine and code, two stitches long, one slow and one quicker. Read that page for how the threads and the hook work. [stitch_shot.py](stitch_shot.py) holds the parts this machine began with, and the camera.

One shaft angle $`\varphi`$, counted in turns, drives everything.

| Part | Moves as |
|---|---|
| Needle point | $`z=z_0+15.6\,(1+\cos2\pi\varphi)`$, a crank |
| Hook | $`4\pi(\varphi-0.58)`$, twice the speed of the shaft |
| Cloth | 3.6 mm a stitch, only while the needle is clear of it |

## Two stitches at two speeds

The shaft turns by a quadratic in film time $`s`$, so it gathers speed evenly with no jolt between the slow stitch and the quick one:

```math
\varphi(s)=0.06+1.05\left(\tfrac{s}{9}\right)+0.99\left(\tfrac{s}{9}\right)^2
```

## A mistake worth knowing about

In the first version the lower thread left the wrong side of the bobbin. The upper loop slid straight through it, and that only came to light while planning the close-up. Drawing threads by hand lets them do impossible things. The version here simulates them, which is why it can't happen again.

[All fourteen](../README.md)
