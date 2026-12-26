# worn-paint

| `make.py` | `make.py new` |
|---|---|
| ![A green bracket, chipped to bare metal along its edges, dirt in its corners](worn-paint.jpg) | ![The same bracket, clean](worn-paint-new.jpg) |

One material, one number apart. Paint goes from the edges first, and dirt stays in the hollows, because the mesh knows where both are.

```bash
python3 make.py draft && bash ../../lib/build.sh worn-paint && bash ../../lib/render.sh worn-paint
```

## Where the edges are

![Edges red, hollows blue, flat faces plain](../../docs/figures/curvature.png)

The mesher stores [`curvature_at`](../../lib/mesh.h#L24-L29) each vertex: over zero on an outside edge, under zero in a hollow, zero on the flat. It is in 1/cm, so an edge of 1 mm radius gives about 10, at any cell size.

`curvature_at` looks over `feature`, 0.05 cm here. A sharper edge than that still reads as an edge.

## How the wear is worked out

A `user_data_float` node called `bend` reads it, and this OSL turns it into how far gone the paint is:

<!-- code: make.py wear -->
```c
shader wear(float bend = 0, float age = 1, output float out = 0) {
    point p = transform("object", P);
    float rough = 0.6 * noise("perlin", p * 1.3) + 0.3 * noise("perlin", p * 5.1) + 0.15 * noise("perlin", p * 19.0);      // chips: large, small, tiny
    float edge = smoothstep(1.0, 14.0, bend);                       // sharp outside edges go first
    float knocks = smoothstep(0.36, 0.50, noise("perlin", p * 2.3 + 7.0)) * smoothstep(-0.10, 0.25, noise("perlin", p * 11.0));
    out = clamp(age * (0.95 * edge + 1.15 * rough + 0.55 * knocks), 0, 1);
}
```

- `rough` is noise at three sizes. Chips of one size look printed.
- `edge` is how sharp the edge is, from 0 to 1.
- They are **added**. So an edge wears where the noise agrees, and a flat face still loses a chip here and there.

`gone` then sets everything else: over 0.5 is red primer, over 0.6 is steel. `paint_colour`, `is_metal` and `paint_rough` all read that same number, so colour, metalness and roughness change at the same line.

## Dirt and dust

```c
float dirt = age * (0.75 * smoothstep(0.4, 2.0, -bend) + ...);   // hollows hold grime
float dust = age * 0.22 * smoothstep(0.5, 1.0, n[1]);            // what faces up holds dust
```

Note the `-bend`. Writing `smoothstep(-0.4, -2.0, bend)` looks the same and puts the dirt on the flat faces: the lower edge has to come first.

## The bracket

[`bracket`](node.cpp#L5-L17) joins a foot, a cheek, a web and two ribs with fillets of different sizes, as a casting has. `std::fabs(p.x)` makes both sides at once. The bolts are each turned by a different angle.

## Change it

- `age` runs from 0 to 1.
- For wear where hands or parts rub, add a mask of your own to `gone`: a distance to the place, through `smoothstep`.

## In the Arnold docs

[OpenPBR Surface](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/arnold_user_guide_ac_surface_shaders_ac_open_pbr_html.html) · [OSL shaders](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/arnold_user_guide_ac_shading_ac_osl_shaders_html.html) · [OSL language](https://open-shading-language.readthedocs.io/)
