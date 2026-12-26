# taking-apart

![A ball bearing pulled apart along its axis, with labels](taking-apart-labelled.jpg)

| `make.py together` | `make.py drawing` |
|---|---|
| ![The bearing whole](taking-apart-together.jpg) | ![The same parts as a line drawing](taking-apart-drawing.jpg) |

One model, three pictures.

```bash
python3 make.py draft && bash ../../lib/build.sh taking-apart && bash ../../lib/render.sh taking-apart
python3 label.py out/taking-apart.jpg labelled.jpg
python3 make.py draft drawing && VIEW=plain bash ../../lib/render.sh taking-apart drawing
```

## A table of parts

Each part has a place where it belongs, and a distance to go along the axis when the bearing comes apart:

```python
PARTS = {'shield_front': ('shield', 'shield', 0.76, 9.2), 'inner': ('inner', 'steel', 0, 5.6), ...}
where = lambda home, away: CENTRE + AXIS * (home + apart * away)
```

`apart` runs from 0 to 1, so anything between is a frame of an animation.

**Pull things apart along the line they go together on.** The eye then puts them back. Keep them in order, and leave enough room to see each one whole.

## The parts fit

They were modelled closed, in one set of numbers at the top of [node.cpp](node.cpp): the balls' circle, their radius, the width. [`groove`](node.cpp#L8-L8) is cut into both rings, and [`cage`](node.cpp#L14-L22) has pockets the size of a ball. Render `together` as well. It shows any part that pokes through another, and in an early version the brass cage did.

## Labels that can't drift

[`on_picture`](../../lib/usdkit.py#L146-L150) says where a point of the scene lands in the picture:

<!-- code: ../../lib/usdkit.py on_picture -->
```python
def on_picture(stage, p):
    """Where a point of the scene lands in the picture: across and down, 0 to 1 from the top left."""
    c = UsdGeom.Camera(stage.GetPrimAtPath('/camera')); m = np.array(c.GetPrim().GetAttribute('xformOp:transform').Get()); q = np.array(p, float) - m[3, :3]
    x, y, z = q @ m[0, :3], q @ m[1, :3], -(q @ m[2, :3]); f = c.GetFocalLengthAttr().Get()
    return 0.5 + x / z * f / c.GetHorizontalApertureAttr().Get(), 0.5 - y / z * f / c.GetVerticalApertureAttr().Get()
```

`make.py` writes that for the top of each part to `labels.json`, and `label.py` draws the lines there. Move the camera, run both again, and the labels follow.

## The drawing

The same shapes with Arnold's `toon` surface and `contour_filter`, which draws a line where the surface turns by more than `angle_threshold` or ends. It can't disagree with the render, because it is the same model.

View it with `VIEW=plain`. A film-like view turns white paper grey.

## In the Arnold docs

[Toon](https://help.autodesk.com/view/ARNOL/ENU/?guid=arnold_user_guide_ac_surface_shaders_ac_toon_html) · [Toon edges and the contour filter](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-toon/arnold_user_guide_ac_toon_ac_toon_edge_html.html)
