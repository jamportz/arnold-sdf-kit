# Arnold SDF kit

![Three thousand rubber ducks, one of them looking at you](skills/arnold-sdf-kit/recipes/crowd/crowd.jpg)

**Model with signed distance functions. Render in [Arnold](https://arnoldrenderer.com).** See the [web page](https://jamportz.github.io/arnold-sdf-kit/), where you can play with one.

A signed distance function, or SDF, takes a point and says how far it is from a surface. That is enough to describe a duck, a bearing or a tumbler of iced water in a few lines of C++. This kit turns those lines into geometry inside Arnold, so shapes modelled in code get a production renderer: OpenPBR, nested dielectrics, subsurface scattering, light groups, denoising.

```cpp
float weld(V3 p) {                                      // a post, welded to a slab
    return round_union(slab(p), cylinder_z(p, 1.3f, 1.6f), 0.9f);
}
```

Nothing here was modelled by hand, scanned or downloaded. Every hard part is a distance function. Fibres and hoses are curves.

There are two ways to use it. **Read it** as worked examples: ten small scenes and fourteen larger shots, each explained with links to the exact lines. Or **install it as a Claude skill**, and Claude can model and render in Arnold in your own projects.

| | | |
|---|---|---|
| [![](skills/arnold-sdf-kit/recipes/first-part/first-part.jpg)](skills/arnold-sdf-kit/recipes/first-part/README.md) **[First part](skills/arnold-sdf-kit/recipes/first-part/README.md)** | [![](skills/arnold-sdf-kit/recipes/nested-glass/nested-glass.jpg)](skills/arnold-sdf-kit/recipes/nested-glass/README.md) **[Glass inside glass](skills/arnold-sdf-kit/recipes/nested-glass/README.md)** | [![](skills/arnold-sdf-kit/recipes/knitting/knitting.jpg)](skills/arnold-sdf-kit/recipes/knitting/README.md) **[Knitting](skills/arnold-sdf-kit/recipes/knitting/README.md)** |
| [![](skills/arnold-sdf-kit/recipes/worn-paint/worn-paint.jpg)](skills/arnold-sdf-kit/recipes/worn-paint/README.md) **[Worn paint](skills/arnold-sdf-kit/recipes/worn-paint/README.md)** | [![](skills/arnold-sdf-kit/recipes/settled/settled.jpg)](skills/arnold-sdf-kit/recipes/settled/README.md) **[Settled by physics](skills/arnold-sdf-kit/recipes/settled/README.md)** | [![](skills/arnold-sdf-kit/recipes/cables/cables.jpg)](skills/arnold-sdf-kit/recipes/cables/README.md) **[Cables](skills/arnold-sdf-kit/recipes/cables/README.md)** |
| [![](skills/arnold-sdf-kit/recipes/shaping/shaping.jpg)](skills/arnold-sdf-kit/recipes/shaping/README.md) **[Shaping](skills/arnold-sdf-kit/recipes/shaping/README.md)** | [![](skills/arnold-sdf-kit/recipes/taking-apart/taking-apart-labelled.jpg)](skills/arnold-sdf-kit/recipes/taking-apart/README.md) **[Taking apart](skills/arnold-sdf-kit/recipes/taking-apart/README.md)** | [![](skills/arnold-sdf-kit/recipes/light-mixer/light-mixer.jpg)](skills/arnold-sdf-kit/recipes/light-mixer/README.md) **[Light mixer](skills/arnold-sdf-kit/recipes/light-mixer/README.md)** |

The ducks are [Crowd](skills/arnold-sdf-kit/recipes/crowd/README.md).

## Fourteen shots, with the maths

[![A water balloon, half its skin gone](skills/arnold-sdf-kit/examples/white-table/balloon/balloon.jpg)](skills/arnold-sdf-kit/examples/white-table/balloon/README.md)

Larger examples for when something has to be worked out first: [a frying egg](skills/arnold-sdf-kit/examples/white-table/egg/README.md), [a bursting balloon](skills/arnold-sdf-kit/examples/white-table/balloon/README.md), [Velcro letting go](skills/arnold-sdf-kit/examples/white-table/velcro/README.md), [a sewing machine's stitch](skills/arnold-sdf-kit/examples/white-table/lock/README.md), [a machine that writes](skills/arnold-sdf-kit/examples/white-table/writer/README.md), [a wire that casts three pictures](skills/arnold-sdf-kit/examples/white-table/shadow/README.md) and more. Each page explains the equations and links to the code that solves them. [See all fourteen](skills/arnold-sdf-kit/examples/white-table/README.md).

## How it works

![Boxes narrow down on an outline, each cell it crosses gets a point, and the points are joined](skills/arnold-sdf-kit/docs/figures/mesher.png)

1. **Write the shape** as a distance function, from the pieces in [`sdf.h`](skills/arnold-sdf-kit/lib/sdf.h): solids, fillets, pockets, seams, repeats.
2. **A procedural meshes it** as Arnold loads the scene. It searches from coarse to fine, so only space near the surface is looked at, and it warns if a function could leave holes.
3. **USD holds the rest:** which parts, how fine, where, what they are made of. A scene is a short text file.

This suits a language model. A fillet is a number, a screw is a line, and every change shows in a diff. [How it works](skills/arnold-sdf-kit/docs/method.md) goes through the code.

## Use it with Claude

In Claude Code:

```bash
claude plugin marketplace add jamportz/arnold-sdf-kit
claude plugin install arnold-sdf-kit@arnold-sdf-kit
```

Then ask for what you want:

> Make a brass desk lamp with a cloth cable, in Arnold. Start with one material and show me the shape.

> There are black lines where the liquid meets the bottle. What's wrong?

Claude reads [`SKILL.md`](skills/arnold-sdf-kit/SKILL.md), picks the nearest recipe and works from that. It works best where it can run Arnold, look at the picture and try again.

## Use it yourself

You need Arnold, a C++17 compiler, and Python 3. Arnold isn't included. Without a licence it adds a watermark.

```bash
pip install -r requirements.txt
export ARNOLD_ROOT=/path/to/arnold          # it holds bin/kick and include/
cd skills/arnold-sdf-kit/recipes/first-part
python3 make.py draft                       # writes scene.usda
bash ../../lib/build.sh first-part          # compiles node.cpp
bash ../../lib/render.sh first-part         # renders, and writes out/first-part.jpg
```

Leave out `draft` for final quality.

## What is here

| | |
|---|---|
| [recipes](skills/arnold-sdf-kit/recipes) | Ten recipes: `node.cpp` makes the shapes, `make.py` the scene |
| [examples/white-table](skills/arnold-sdf-kit/examples/white-table) | Fourteen whole shots: their maths, simulations and scenes |
| [lib](skills/arnold-sdf-kit/lib) | What they share: about 400 lines of C++ headers, a Python module over USD, and three scripts |
| [docs/method.md](skills/arnold-sdf-kit/docs/method.md) | How it works, with the code explained |
| [docs/toolkit.md](skills/arnold-sdf-kit/docs/toolkit.md) | Every function, on one page |
| [docs/settings.md](skills/arnold-sdf-kit/docs/settings.md) | Samples, denoising, colour, size |
| [docs/faults.md](skills/arnold-sdf-kit/docs/faults.md) | What you see, why, and what to do |
| [docs/machines.md](skills/arnold-sdf-kit/docs/machines.md) | What makes a machine look real |
| [docs/arnold-docs.md](skills/arnold-sdf-kit/docs/arnold-docs.md) | Links into Autodesk's own documentation |
| [docs](docs) | The web page |
| [tests](tests) | Checks that need no Arnold |

## How far it has been checked

Every recipe was built and rendered in Arnold 7.5.4.3 on Linux on 26 December 2026, on a rented 16-core machine. The pictures here are those renders, at these sizes:

| Recipe | Pixels | Time | Memory |
|---|---|---|---|
| taking-apart | 1280 × 800 | 21 s | 1.9 GB |
| shaping | 1200 × 853 | 20 s | 1.9 GB |
| worn-paint | 1200 × 960 | 20 s | 2.0 GB |
| cables | 1260 × 900 | 25 s | 2.1 GB |
| first-part | 800 × 1000 | 45 s | 1.5 GB |
| knitting, 5.2 million points | 960 × 1200 | 1 min 2 s | 2.4 GB |
| settled | 1125 × 900 | 1 min 45 s | 2.5 GB |
| nested-glass | 800 × 1000 | 2 min 25 s | 1.4 GB |
| crowd, 9,000 instances | 1440 × 810 | 2 min 44 s | 2.1 GB |

They used 2 to 7 samples a pixel and a threshold of 0.045, between `draft` and final.

The [white-table shots](skills/arnold-sdf-kit/examples/white-table/README.md#checked) are held to a different standard, set out on their own page. Their code was compared with the working version scene by scene, but hasn't been rendered again since it was tidied for this repository.

Not checked: Windows and macOS, GPU rendering, other versions of Arnold, and the full sizes and final samples that `make.py` writes without `draft`. The scripts are for Linux and macOS shells.

The [faults](skills/arnold-sdf-kit/docs/faults.md) page says which entries were met here and which were carried over from earlier projects.

## Where it came from

The recipes' methods come from [H5](https://github.com/jamportz/h5-arnold), an invented household robot, and from RYS, a robot cat. H5's repository is the large worked example: a whole character, his clothes and a crowd of 2,046.

jamportz directed. Claude wrote the code and the words.

## Licence

[MIT](LICENSE). Arnold is Autodesk's and has its own licence. This isn't an Autodesk project.
