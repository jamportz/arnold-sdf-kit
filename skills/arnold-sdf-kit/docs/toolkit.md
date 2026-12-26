# The toolkit, on one page

Three C++ headers, one Python module, three scripts. None of it knows what you are making.

## `sdf.h`: shapes

| Call | Makes |
|---|---|
| [`sphere`](../lib/sdf.h#L11-L11)`(p, r)` | A ball |
| [`box`](../lib/sdf.h#L13-L17)`(p, half_size, r)` | A box with edges of radius r |
| [`capsule`](../lib/sdf.h#L19-L22)`(p, a, b, r)` | A rod with round ends |
| [`cylinder_y`](../lib/sdf.h#L44-L45)`(p, R, half_length, r)` and `cylinder_z` | A cylinder along that axis |
| [`torus_y`](../lib/sdf.h#L24-L24)`(p, R, r)` and `torus_z` | A ring |
| [`pebble`](../lib/sdf.h#L70-L75)`(p, half_size, m)` | From an ellipsoid (0) to a soft box (1). Overstates by up to 1.6 |

| Call | Does |
|---|---|
| [`round_union`](../lib/sdf.h#L29-L32)`(a, b, r)` | Joins, with a fillet |
| [`round_sub`](../lib/sdf.h#L37-L37)`(a, b, r)` | Cuts b out of a, with a rounded edge |
| [`round_inter`](../lib/sdf.h#L33-L36)`(a, b, r)` | Keeps what is in both |
| [`smin`](../lib/sdf.h#L39-L42)`(a, b, k)` | Blends like dough |
| [`sink`](../lib/sdf.h#L51-L55)`(d, z, e, h, lip, foot)` | Presses the outline e into a face, h deep |
| [`line`](../lib/sdf.h#L56-L57)`(d, z, e, w, h, lip)` | A shut line along e = 0 |
| [`around`](../lib/sdf.h#L62-L67)`(x, y, R, n)` | Folds space so one thing appears n times round a circle |

## `mesh.h`: distance to quads

| Call | Does |
|---|---|
| [`mesh`](../lib/mesh.h#L151-L161)`(f, lo, hi, cell, lipschitz, feature)` | The surface inside a box, as quads |
| [`overstates`](../lib/mesh.h#L31-L44)`(f, lo, hi, cell)` | Looks for proof that f overstates: 1 if none |
| [`cached`](../lib/mesh.h#L167-L177)`(dir, key, make)` | Reads a finished mesh, or makes and keeps it |

## `arnold_kit.h`: procedurals

| Call | Does |
|---|---|
| [`add_part`](../lib/arnold_kit.h#L43-L52)`(kids, node, name, f, lo, hi, cell, lipschitz)` | A part from its distance function |
| [`add_mesh`](../lib/arnold_kit.h#L32-L41)`(kids, node, name, mesh)` | A mesh you made yourself |
| [`add_strands`](../lib/arnold_kit.h#L63-L75)`(kids, node, name, strands, mode)` | Curves: `"thick"` tubes or `"ribbon"` fibres |
| [`flt`](../lib/arnold_kit.h#L13-L13)`(node, name)`, `num`, `vec`, `str` | Read the procedural's own parameters |
| [`KIT_BEGIN`](../lib/arnold_kit.h#L82-L83) and `KIT_METHODS` | The parts of a procedural that are always the same |
| [`describe`](../lib/arnold_kit.h#L77-L79)`(node, methods, name)` | Registers it, in `node_loader` |

## `usdkit.py`: scenes

| Call | Does |
|---|---|
| [`new`](../lib/usdkit.py#L16-L20)`(path)` | An empty stage in centimetres, y up |
| [`procedural`](../lib/usdkit.py#L65-L70)`(s, path, node, look, matrix, **params)` | One of your nodes |
| [`material`](../lib/usdkit.py#L103-L109)`(s, path, nodes={}, **params)` | An `openpbr_surface`. `'@name'` connects a node |
| [`matrix`](../lib/usdkit.py#L43-L46)`(at, x, y, z)` | A position and three axes |
| [`block`](../lib/usdkit.py#L73-L78)`(s, path, lo, hi, look)` and [`cove`](../lib/usdkit.py#L81-L87)`(s, look)` | A box; a floor that curves up into a wall |
| [`lamp`](../lib/usdkit.py#L119-L125)`(s, name, at, aim, size, radiance, colour)` | A rectangular lamp in its own light group |
| [`studio`](../lib/usdkit.py#L128-L133)`(s, aim, scale)` | A soft window, a small hard sun, a strip from behind |
| [`camera`](../lib/usdkit.py#L138-L143)`(s, at, aim, fov, size, fstop)` | `fov` is across the shorter side |
| [`on_picture`](../lib/usdkit.py#L146-L150)`(s, point)` | Where a point lands in the picture |
| [`render`](../lib/usdkit.py#L157-L173)`(s, out, size, **options)` | Settings, layers, denoiser. Extra options go to Arnold by name |

## Scripts

| Script | Does |
|---|---|
| [`build.sh`](../lib/build.sh) `NAME...` | Compiles `recipes/NAME/node.cpp` against `$ARNOLD_ROOT` |
| [`render.sh`](../lib/render.sh) `NAME [SCENE] [more for kick]` | Renders, shows the warnings, develops a JPEG |
| [`develop.py`](../lib/develop.py) `IN.exr OUT.jpg [stops] [layer]` | EXR to JPEG. `VIEW=agx` or `VIEW=plain` for other views |
