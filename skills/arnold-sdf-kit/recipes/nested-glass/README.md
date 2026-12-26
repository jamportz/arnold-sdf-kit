# nested-glass

| With priorities | Without |
|---|---|
| ![Iced water, clear, with bubbles in the ice](nested-glass.jpg) | ![The same glass: the ice is heavy and dark, and the bubbles are gone](nested-glass-wrong.jpg) |

Both pictures are the same scene. On the right, `dielectric_priorities` is off. The ice looks like lead crystal, because each surface is worked out as if air were on its other side, and the bubbles have vanished.

Real ice in water is hard to see. Their indices are 1.31 and 1.333, so light hardly bends between them.

```bash
python3 make.py draft && bash ../../lib/build.sh nested-glass && bash ../../lib/render.sh nested-glass
python3 make.py draft wrong && bash ../../lib/render.sh nested-glass wrong      # to compare
```

## Overlap, then number

![A block cut from the side of the glass: a strip of it is claimed by both the glass and the water](../../docs/figures/priority.png)

Where water meets glass there is one surface, not two. Two meshes can't share one exactly, so don't try:

1. Model every clear thing as a whole, closed shape.
2. Let it reach a little way into whatever it touches.
3. Give each a `dielectric_priority`. Where two overlap, the higher number is really there.

<!-- code: make.py clear -->
```python
def clear(name, ior, priority, tint=(1, 1, 1), depth=0.0):
    """tint: the colour of white light after `depth` centimetres of it."""
    material(s, '/looks/' + name, base_weight=0.0, transmission_weight=1.0, specular_roughness=0.0, specular_ior=ior,
             transmission_color=tint, transmission_depth=depth, dielectric_priority=priority)
```

| Material | `specular_ior` | `dielectric_priority` |
|---|---|---|
| Glass | 1.52 | 4 |
| Air | 1.0 | 3 |
| Ice | 1.31 | 2 |
| Water | 1.333 | 1 |

**Air is a material too.** A bubble is a ball of index 1 whose priority beats the ice and the water it sits in.

## The water

<!-- code: node.cpp water -->
```cpp
static float water(V3 p) {       // wider than the hollow by half the wall, so that it reaches into the glass on every side
    const float r = length(p.x, p.z), wide = outside(p.y) - 0.5f * kWall;
    const float top = kLevel + 0.12f * std::exp((r - wide + 0.5f * kWall) * 7);      // it climbs where it meets the glass
    return 0.85f * round_inter(round_inter(r - wide, kFoot - 0.12f - p.y, 0.5f), p.y - top, 0.02f);
}
```

- `wide` is where the overlap is made: half of the wall beyond the inside of the glass.
- `top` climbs in the last millimetres before the glass. Without that meniscus the water looks like a disc.
- `0.85` keeps the distance honest, since the climb makes it overstate.

[`ice`](node.cpp#L33-L40) is four boxes with noise in their faces. [`air`](node.cpp#L53-L64) places small balls as plain quads, because they are too small and too many to mesh one by one.

## Light it from behind

Glass is lit by what is seen through it. The lamp called `glow` stands behind the tumbler. `GI_transmission_depth` is 24: a ray through this glass crosses a dozen surfaces.

## In the Arnold docs

[Nested dielectrics](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-standard-surface/ac-transmission/arnold_user_guide_ac_transmission_ac_nested_dielectrics_html.html) · [OpenPBR Surface](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/arnold_user_guide_ac_surface_shaders_ac_open_pbr_html.html)
