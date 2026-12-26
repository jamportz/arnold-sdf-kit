# knitting

![Stocking stitch in three wools, close enough to see fibres](knitting.jpg)

Every stitch is a loop through the one below it. Every fibre is a curve.

```bash
python3 make.py draft && bash ../../lib/build.sh knitting && bash ../../lib/render.sh knitting
```

## 1. One stitch

![Four rows of loops, each drawn through the row below. One row is red](../../docs/figures/stitch.png)

*The same formula as the recipe, drawn with a thinner yarn.*

<!-- code: node.cpp loop -->
```cpp
// The middle of the yarn in one stitch, for t from 0 to 1. x: across, in stitches. y: up, in rows. z: out, in yarn radii
static V3 loop(float t) {
    const float a = kTau * t;
    return {t + 0.20f * std::sin(2 * a), -0.86f * std::cos(a) + 0.06f * std::cos(3 * a), -0.65f * std::cos(2 * a) + 0.10f * std::cos(4 * a)};
}
```

`t` runs from 0 to 1 along one stitch.

- **Up:** the yarn starts at the bottom, rises to the top at `t` = 0.5 and comes back. `0.86` is nearly a whole row each way, so a loop reaches into its neighbours above and below.
- **Across:** the `sin` term makes the loop wider at its head than at its neck.
- **Out:** the legs come forward, and the head and foot lie behind. That puts each row through the one below without a collision to solve.

The sign of that `sin` matters. With a minus, every loop crosses over itself, and the cloth looks tangled in a way that is hard to place. Drawing one stitch large showed it at once.

## 2. A frame along the yarn

[`knit_row`](node.cpp#L18-L51) finds the middle of the yarn along a whole row, then needs two directions across it at every point to wind fibres round. Each step carries the last frame forward and only straightens it:

```cpp
U[q] = normalize(U[q - 1] - T[q] * dot(U[q - 1], T[q]));
```

A frame worked out afresh at each point would flip where the curve bends the other way, and the yarn would flip with it.

## 3. Spin it

![Three plies twisted together, coming apart at one end to show the fibres in each](../../docs/figures/yarn.png)

`A` is a ply's angle round the yarn, and `B` a fibre's angle round its ply. They turn opposite ways, as in real yarn, where the two twists hold each other.

Each fibre also wanders between the middle and the outside of its ply. Without that the yarn looks like cable.

## 4. Make it wool

Loose ends finish it: short hairs that leave the surface and thin out. Set the loop at step 4 to nothing and the same swatch looks like plastic.

## One material for all of it

The strand's `tint` carries two things. Its whole number says which wool, and its fraction is that fibre's own shade. `user_data_float` reads it, and a few lines of OSL turn it into a colour.

## Change it

- `fibres` and `fibre` (its radius): 45 at 0.0035 here. From further off, use fewer and thicker.
- [`wrap`](node.cpp#L15-L16) says where the cloth lies. Swap the cylinder for any surface that takes a position across and along.
- Purl, ribs and cables move or flip loops by column. [H5's jumper](https://github.com/jamportz/h5-arnold/blob/main/plugin/wool.h) reads them from a chart.

This places stitches by rule. It doesn't simulate cloth, so nothing drapes or folds by itself.

## In the Arnold docs

[Curves](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shapes/arnold_user_guide_ac_shapes_ac_curves_html.html) · [All shaders](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_shading_html.html) · [OSL shaders](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/arnold_user_guide_ac_shading_ac_osl_shaders_html.html)
