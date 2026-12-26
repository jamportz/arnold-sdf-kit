---
name: arnold-sdf-kit
description: Model with signed distance functions (SDFs) and render in Arnold - shapes as C++ functions meshed by an Arnold procedural, scenes in USD, OpenPBR and OSL materials, light, sampling, denoising - and work out what went wrong in a render. Use when someone wants to build, render, light, debug or speed up something in Arnold, kick, MtoA or arnold-usd from code, write an Arnold procedural or shader, use SDFs in a production renderer, or make liquids in glass, worn paint, cables, exploded views, crowds, knitting or settled objects. Also when someone wants the maths and code behind a simulated or procedural shot - heat, melting, liquids, ripples, clouds, threads, elastic rods, gears, folding, spirals, shadow art.
---

# Arnold SDF kit

**Every hard shape here is a signed distance function (SDF):** a C++ function that takes a point and returns how far it is from the surface. A procedural meshes it as Arnold loads the scene. Fibres and hoses are curves. There are no model files.

This is a set of small, complete recipes, each rendered in Arnold, and the toolkit they share. Copy the nearest one and change it. Don't start from nothing.

Everything is beside this file, in `${CLAUDE_SKILL_DIR}`. It may be a read-only copy, so **copy `lib/` and the recipe you need into the person's project**, keeping the two folders' places (`lib/` and `recipes/NAME/`), and work there.

## Find out first

1. Is Arnold here? Look for `$ARNOLD_ROOT/bin/kick`, then for a Maya, Houdini or standalone install. If there is none, ask. You can still write the code and scenes.
2. `kick --version`. The recipes were rendered with 7.5.4.3 on Linux.
3. `kick -licensecheck`. Without a licence pictures come out with a watermark.
4. How many cores and how much memory? Each recipe says what it needed.

Never download Arnold, enter a licence, or start paid machines without the person's yes.

## Which recipe

| They want | Copy | It shows |
|---|---|---|
| Any object, or their first | [first-part](recipes/first-part/README.md) | One procedural, two materials, a studio |
| Fillets, pockets, seams, holes, soft blends | [shaping](recipes/shaping/README.md) | Each operation on its own tile |
| Glass, liquid, ice, bubbles | [nested-glass](recipes/nested-glass/README.md) | Closed shapes that overlap, with priorities |
| Cloth, wool, yarn, fibres, hair | [knitting](recipes/knitting/README.md) | Curves by the million, with a number for each strand |
| Something used, painted, chipped, dirty | [worn-paint](recipes/worn-paint/README.md) | Curvature stored at every vertex, read by OSL |
| Hoses, wires, screws, connectors | [cables](recipes/cables/README.md) | Named ports, slack, braid |
| Thousands of anything | [crowd](recipes/crowd/README.md) | Instances, and colour by place |
| Exploded views, labels, line drawings | [taking-apart](recipes/taking-apart/README.md) | An axis, a table of parts, the toon shader |
| Piles, spills, things at rest | [settled](recipes/settled/README.md) | A physics simulation in the renderer's units |
| Relighting without a new render | [light-mixer](recipes/light-mixer/README.md) | Light groups, added up afterwards |

**Nothing there fits, and something has to be worked out?** [examples/white-table](examples/white-table/README.md) holds fourteen whole shots with their maths: heat through an egg, a bursting balloon, milk in coffee, clouds, Velcro, sewing thread, cams and gears, folding wings, melting ice, shells, shavings, shadow sculpture. Its first table goes from a problem to the page that solves it. Read that one page and take the function you need, not the whole shot. They are in millimetres with z up, so turn the axes and divide by ten.

Read when you need it:

- [docs/method.md](docs/method.md): how distance functions become meshes, with the code explained
- [docs/toolkit.md](docs/toolkit.md): every function in `lib/`, on one page
- [docs/settings.md](docs/settings.md): samples, denoising, colour, 8K
- [docs/faults.md](docs/faults.md): what you see, why, what to do. **Read it whenever a picture looks wrong**
- [docs/arnold-docs.md](docs/arnold-docs.md): links into Autodesk's own documentation, page by page
- [docs/machines.md](docs/machines.md): what makes a machine look real

## The loop

```bash
export ARNOLD_ROOT=/path/to/arnold
cd recipes/NAME && python3 make.py draft          # writes scene.usda
bash ../../lib/build.sh NAME                      # compiles node.cpp; only when the C++ changed
bash ../../lib/render.sh NAME                     # renders, prints the log's warnings, writes out/*.jpg
```

1. **Open the JPEG and look.** Judge it as a stranger would. A clean log is not a good picture.
2. Fix one thing, render again. Settle shape, framing, light and colour in `draft`. Final samples come once, at the end.
3. Read every `WARNING`. `[kit] ... may have holes` means a distance function overstates: see [method.md](docs/method.md).
4. For a small fault in a large picture, render only those pixels: `render.sh NAME scene -rg x0 y0 x1 y1`.
5. Say what you didn't check.

## Rules

- Centimetres, y up, z to the front.
- To make a shape, write its distance function from the pieces in [`sdf.h`](lib/sdf.h). Don't write vertices.
- C++ makes shapes. Python writes USD. USD holds numbers, materials and poses. Don't put a colour or a pose in C++.
- Never edit a generated `.usda` by hand. Change `make.py`.
- Parts that meet overlap a little. Surfaces that only touch give black lines and light leaks.
- A distance may be understated. It must never be overstated.
- One material to a prim. Two materials means two parts.
- Random numbers depend on what they are for, `Rng(seed, which, index)`, so a scene comes out the same on any number of threads.
- Unsure of a node or parameter? `kick -nodes`, `kick -info openpbr_surface`. Never guess a name.
