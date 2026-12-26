# White table

Fourteen short studio shots, each with something worked out underneath: heat, falling water, folding, thread. Every page gives the picture, the maths in full, and links to the lines that do it.

| | | |
|---|---|---|
| [![](egg/egg.jpg)](egg/README.md) **[Frying egg](egg/README.md)**<br>The white sets from the pan upwards while hot fat foams round it. | [![](balloon/balloon.jpg)](balloon/README.md) **[Water balloon](balloon/README.md)**<br>A pin goes in, and the rubber is gone before the water has begun to fall. | [![](coffee/coffee.jpg)](coffee/README.md) **[Iced coffee](coffee/README.md)**<br>Cold milk falls through iced coffee, in a wet glass. |
| [![](rain-cloud/rain-cloud.jpg)](rain-cloud/README.md) **[Rain cloud](rain-cloud/README.md)**<br>A cloud the size of a loaf rains into a glass of water. | [![](velcro/velcro.jpg)](velcro/README.md) **[Velcro](velcro/README.md)**<br>Five millimetres across: the hooks catch, bend and let go. | [![](lock/lock.jpg)](lock/README.md) **[Sewing close-up](lock/README.md)**<br>One lockstitch, slowed down to eighteen seconds. |
| [![](stitch/stitch.jpg)](stitch/README.md) **[Sewing stitch](stitch/README.md)**<br>A lockstitch, cut open along the seam. | [![](writer/writer.jpg)](writer/README.md) **[Writing machine](writer/README.md)**<br>Three cams turn a handwritten word into the motion of a pen. | [![](ladybird/ladybird.jpg)](ladybird/README.md) **[Ladybird](ladybird/README.md)**<br>It climbs a pencil, opens its wing cases, unfolds its wings and goes. |
| [![](ice/ice.jpg)](ice/README.md) **[Melting ice](ice/README.md)**<br>An ice cube melts until it can't hold up the key inside it. | [![](snail/snail.jpg)](snail/README.md) **[Snail](snail/README.md)**<br>A garden snail crosses the table and leaves a wet trail. | [![](pencil/pencil.jpg)](pencil/README.md) **[Pencil sharpener](pencil/README.md)**<br>A shaving peels off with the pencil's own painted, scalloped edge. |
| [![](hooks/hooks.jpg)](hooks/README.md) **[Hooks and loops](hooks/README.md)**<br>Two strips of fastener tape are pulled apart. | [![](shadow/shadow.jpg)](shadow/README.md) **[Shadow sculpture](shadow/README.md)**<br>One tangle of wire casts a horse, then a face, then a word. | |

**These are bigger and rougher than the [recipes](../../recipes).** A recipe is one idea in under 100 lines. These are whole shots of 300 to 2,000 lines, written fast to make a picture. Take the idea and the function you need, not the file.

## Which one has the maths I need?

| For | Look at |
|---|---|
| Heat moving through something | [egg](egg/README.md) (one direction), [ice](ice/README.md) (all round, with melting) |
| Liquid with a free surface, surface tension | [balloon](balloon/README.md) |
| Liquid in liquid, smoke, buoyancy | [coffee](coffee/README.md) |
| Ripples | [rain-cloud](rain-cloud/README.md) (wave equation), [ice](ice/README.md) (shallow water), [balloon](balloon/README.md) (each wave at its own speed) |
| The shape of a drop or a puddle | [balloon](balloon/README.md), [ice](ice/README.md) |
| Rods, wires, hair with contact and friction | [velcro](velcro/README.md) |
| Threads and ropes pulled tight round things | [lock](lock/README.md) |
| Bending springs by the hundred | [hooks](hooks/README.md) |
| Gears, cams, linkages | [writer](writer/README.md) |
| Folding, origami | [ladybird](ladybird/README.md) |
| Peeling, rolling, unrolling without stretch | [pencil](pencil/README.md) |
| Walking without sliding feet | [ladybird](ladybird/README.md) |
| Shells, horns, spirals | [snail](snail/README.md) |
| Clouds: shape and light | [rain-cloud](rain-cloud/README.md) |
| Clear things inside clear things | [coffee](coffee/README.md), [egg](egg/README.md) |
| Shadows that make pictures, shortest routes | [shadow](shadow/README.md) |

## Run one

You need Python 3 and a C compiler with OpenMP. For pictures you also need Arnold and, for a clip, `ffmpeg`.

```bash
cd examples/white-table
pip install -r requirements.txt
export ARNOLD_ROOT=/path/to/arnold      # leave out to build only the simulations
bash build.sh                           # C simulations, and the two Arnold plug-ins
python3 render.py pencil 111 --size 540
```

| | |
|---|---|
| `render.py NAME 111` | One frame at 1080, developed to `out/NAME_0111.jpg` |
| `render.py NAME 0-215` | A run of frames, then a film |
| `render.py NAME 111 --scene` | Only writes the `.ass` scene. Needs no Arnold |

Most need nothing else. The balloon, coffee, Velcro and ice must run their simulation first, and their pages give the command.

## How a frame is made

1. [clips.py](common/clips.py) has one function per clip. It takes a frame number and returns the whole scene at that moment. No frame needs the one before it, so they can be rendered in any order. Simulations save their frames first and are then only read.
2. [core.py](common/core.py) has the shapes. A [`Mesh`](common/core.py#L13-L55) is points and faces; [`Curves`](common/core.py#L435-L444) are strands; a [`Vol`](common/core.py#L410-L432) is a grid of density. Any can carry extra numbers for the shaders.
3. [`blur`](common/core.py#L635-L667) takes the scene at this frame and the next and gives every moving thing two positions, so Arnold can blur it. The points must be in the same order in both. The writing machine's spring once wasn't, and it rendered as crumpled foil.
4. [`ass`](common/core.py#L518-L531) writes an Arnold scene. Meshes go into `cache/` under a hash of what is in them, so a part that doesn't change is saved once.
5. Two small plug-ins load them: [wt.cpp](plugin/wt.cpp) for meshes and curves, [wtvol.cpp](plugin/wtvol.cpp) for volumes. The volume skips empty blocks of eight cells.
6. [film.py](common/film.py) develops the picture: a little glow and falloff, a film curve, fine grain.

**Different from the recipes:** millimetres and **z up**, not centimetres and y up; `.ass` scenes, not USD; most shapes meshed in Python, not by a C++ distance function.

## Making it look real

- One small warm lamp, low and behind, with weak cool fill, in a dark room. Large soft lamps made everything look like plastic. See [`studio`](common/studio.py#L161-L209).
- Work from photographs. The egg only convinced once it had grease, foam, burnt crumbs and a pitted rim.
- Look at real sizes. Depth of field, scattering and dew all depend on them.

## Checked

- **The scenes.** The code here was tidied from the working version: one statement to a line, names changed, paths made local. For all fourteen, one frame's scene was built from both and compared. Thirteen matched byte for byte, meshes included. In the rain cloud 7 of 12 million cells differ by one part in 255.
- **The simulations.** Rerun from this folder, the sewing threads and the wire came out exactly as saved. So did the first half second of Velcro and the ice's first frame. The balloon and coffee ran through at a coarse size.
- **Not checked:** the two plug-ins and `render.py`'s Arnold step haven't been run since they were tidied, for want of an Arnold here. The stills came from the working version, in Arnold 7.5.4.3 on Linux, at 1080 × 1080 with 9 or 16 camera samples and the OIDN denoiser.
- **Not finished:** only the egg has been rendered in full in its final form. Each page says where its clip stands.

## Fonts and pictures

[Pacifico and Hanken Grotesk](common/fonts) are under the SIL Open Font License, included beside them. The horse is scikit-image's sample outline. Everything else was made here.
