# Faults and their causes

What you see, why, and what to do. The last column says where each was met: **here** is this repository, **H5** is [the robot](https://github.com/jamportz/h5-arnold), **RYS** is a robot cat built straight on Arnold's C++ API. Most of the RYS ones haven't been tried again.

## The picture

| What you see | Cause | What to do | Met |
|---|---|---|---|
| Thin dark lines on a smooth part, at regular places | The mesh has gaps. A grid point fell exactly on the surface, and neighbouring blocks disagreed about its side | Fixed in `mesh.h`, which shifts the grid. In a mesher of your own, compute shared corners the same way in every block | here |
| Larger holes | A distance function that overstates | Heed the log's `may have holes`. See [method.md](method.md) | H5 |
| An OSL blend is the same everywhere, or inside out | `smoothstep` with its edges the wrong way round | Lower edge first. Turn the value round instead: `smoothstep(0.4, 2, -bend)` | here, H5 |
| A material renders plain white | An OSL shader didn't compile. Arnold logs an error and carries on | Set `abort_on_error`, as `render()` does. `u` and `v` are already names in OSL | H5 |
| An OSL shader ignores its settings | In USD its own parameters need the prefix `param_` | `material()` adds it | H5 |
| Dark lines or silver splinters where clear things meet | Surfaces that only touch, or no priorities | Overlap them and set `dielectric_priority`. See [nested-glass](../recipes/nested-glass/README.md) | H5 |
| Bubbles inside ice or water can't be seen | Air modelled as a hole, or priorities off | Air is a material: index 1, with a priority above what it is in | here |
| Glass goes black in the middle | Too few bounces | `GI_transmission_depth` 24 or more | H5 |
| Glass has a yellow-green cast | `transmission_dispersion` together with sample clamps | Leave dispersion off, or raise both clamps | H5 |
| Knitting looks tangled | Each loop crosses over itself | Draw one stitch large and look. See [knitting](../recipes/knitting/README.md) | here |
| NaN in curves, or a mesh missing vertices | A power of a very small negative number | Clamp to zero before `pow` | H5, RYS |
| White paper in a drawing turns grey | A film-like view transform | `VIEW=plain` | here |
| Speckles left after denoising | A wide pixel filter | `box_filter` at width 1 | RYS |
| Fog can't be seen | It is as bright as what is behind it | Darken the background, or light it from the side | RYS |
| Things look like toys | Fat soft edges, one size of screw, one material | See [machines.md](machines.md) | RYS |

## Arnold and USD

| What happens | What to do | Met |
|---|---|---|
| `USD arnold attribute imager not recognized in options` in the log | Harmless. The denoiser still runs | here |
| A USD PointInstancer of procedurals crashed 7.5.4.3 as shading began | Make `ginstance` nodes from a procedural. See [crowd](../recipes/crowd/README.md) | H5 |
| With several render products, all come out through the first camera | Render one at a time, or write a small program that assigns them, like [`views.cpp`](https://github.com/jamportz/h5-arnold/blob/main/plugin/views.cpp) | H5 |
| A shader named by path in a procedural's parameter comes out unset, with no warning | Only bound materials are made. Give each material its own prim | H5 |
| Procedurals load one at a time | Set the `parallel_init` metadata: `KIT_PARALLEL` | H5, RYS |
| Several nodes in one file don't compile | Arnold's macros define the same names each time. Give each a namespace, as [cables](../recipes/cables/README.md) does | H5 |
| Other programs show nothing | The shapes exist only once the plug-in runs. `kick -bakegeo -resave` writes plain geometry, and it is large | H5 |
| Instances of a hidden shape are hidden too | With the `instancer` node, set `instance_visibility` to 255 for each | RYS |
| An `instancer` ignores the shape's own matrix | Put the whole transform in `instance_matrix` | RYS |
| `noise`, `curvature`, `add` and `subtract` won't link to a float | They output colours. Put `rgb_to_float` between | RYS |
| `implicit` refuses subsurface scattering | Mesh the shape instead | RYS |
| `min_pixel_width` does nothing | It works only on ribbon curves | RYS |
| Tile seams in a `.tx` made by another tool | Load the original image | RYS |
| Textures from a glTF are upside down | Flip v | RYS |
| `windows.h` breaks the build | Include it after `ai.h`, and name nothing `near`, `far`, `small` or `RGB` | RYS |

## The work

| What went wrong | What helped |
|---|---|
| Hours could go on final renders of the wrong design | Final samples only after drafts are approved |
| Faults nobody saw until the end | Zoom in on every picture before calling it done |
| One bad patch in a picture that took an hour | `-rg x0 y0 x1 y1` renders only those pixels |
