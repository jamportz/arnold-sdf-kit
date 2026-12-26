# shaping

![Six clay tiles, two rows of three](shaping.jpg)

Each tile is the same slab, worked by one operation from [`sdf.h`](../../lib/sdf.h).

```bash
python3 make.py draft && bash ../../lib/build.sh shaping && bash ../../lib/render.sh shaping
```

| | Left | Middle | Right |
|---|---|---|---|
| Top | [`weld`](node.cpp#L7-L10): `round_union`, a post with a fillet | [`cut`](node.cpp#L11-L13): `round_sub`, a ball taken out | [`blend`](node.cpp#L14-L18): `smin`, balls that run together |
| Bottom | [`pocket`](node.cpp#L19-L23): `sink`, a cross pressed in | [`seam`](node.cpp#L24-L30): `line`, a hatch and four screws | [`ringed`](node.cpp#L31-L37): `around`, one hole twelve times |

## `sink`: work a face

A face needs three numbers at each point: `d`, the distance to the solid; `z`, the height above the face; and `e`, a distance drawn flat in the face, below zero where the cut goes.

<!-- code: ../../lib/sdf.h sink -->
```cpp
// Sinks the shape e into the face, h deep. lip and foot: the rounding of its upper edge and of its floor
inline float sink(float d, float z, float e, float h, float lip, float foot) {
    const float floor_ = std::max(std::max(z + h, e), d);
    return round_union(round_inter(d, -e, lip), floor_, std::min(foot, h));
}
```

`round_inter(d, -e, lip)` cuts the outline right through. `floor_` is the same solid, cut off `h` below the face. Joining the two puts the floor back, with a fillet round its foot.

So any outline becomes a pocket. The cross is two boxes:

<!-- code: node.cpp pocket -->
```cpp
static float pocket(V3 p) {      // sink: a cross pressed 0.55 deep, with its own lip and floor
    const V2 q{std::fabs(p.x), std::fabs(p.y)};
    const float across = std::min(box(V3(q.x, q.y, 0), V3(2.5f, 0.75f, 1), 0.3f), box(V3(q.x, q.y, 0), V3(0.75f, 2.5f, 1), 0.3f));
    return sink(slab(p), p.z, across, 0.55f, 0.12f, 0.15f);
}
```

## `around`: repeat by folding

<!-- code: ../../lib/sdf.h around -->
```cpp
inline Around around(float x, float y, float R, int n, float start = 0) {
    const float step = kTau / n; float a = std::atan2(y, x) - start;
    const int i = int(std::round(a / step)); a -= step * i;
    const float l = length(x, y);
    return {l * std::cos(a) - R, l * std::sin(a), ((i % n) + n) % n};
}
```

It doesn't make copies. It turns the point back until it lies in the first sector, so one hole is measured and twelve appear, at the cost of one. `i` says which it was: `ringed` makes every third hole larger.

Only the nearest copy is measured. Keep each one well inside its own sector.

`std::fabs(p.x)` does the same for a mirror. `seam` draws one screw and gets four.

## Fillet or blend

`round_union` keeps both shapes exact and fills the corner between them, like a weld. `smin` moves both surfaces wherever they are close, like dough. Machines want the first, bodies the second.

## In the Arnold docs

[Procedural API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__procedurals.html)
