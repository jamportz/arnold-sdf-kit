# cables

![Two boxes joined by three hoses, one of them braided steel](cables.jpg)

A cable that ends in mid-air spoils a machine at a glance. Here one can't.

```bash
python3 make.py draft && bash ../../lib/build.sh cables && bash ../../lib/render.sh cables
```

## Ports have names

`make.py` writes down each port as it places the fitting: where its mouth is, and which way it points. A hose only gives two names.

<!-- code: make.py hose -->
```python
def hose(name, start, end, look='/looks/rubber', **k):
    """A hose is made only if both its ports exist, so none can end in mid-air."""
    missing = [p for p in (start, end) if p not in PORTS]
    if missing: print(f'WARNING: hose {name} is left out: there is no port {", ".join(missing)}'); return
    (a, da), (b, db) = PORTS[start], PORTS[end]
    procedural(s, '/hoses/' + name, 'hose', look, **{'from': tuple(a), 'from_dir': tuple(da), 'to': tuple(b), 'to_dir': tuple(db)}, **k)
```

The last hose in the scene asks for `valve.d`, which doesn't exist. Run `make.py` and it says so:

    WARNING: hose spare is left out: there is no port valve.d

## The route

![A hose between two ports: straight at each end, and hanging below the dashed line between them](../../docs/figures/hose.png)

<!-- code: node.cpp route -->
```cpp
// The middle of a hose. It leaves each port straight along the port's axis, and hangs by `slack` between them
static std::vector<V3> route(V3 a, V3 out_a, V3 b, V3 out_b, float straight, float slack, int n) {
    const V3 a1 = a + out_a * straight, b1 = b + out_b * straight; const float reach = 0.45f * length(b1 - a1) + slack;
    const V3 a2 = a1 + out_a * reach, b2 = b1 + out_b * reach; std::vector<V3> p{a - out_a * 0.3f, a};      // it begins inside the port
    for (int i = 0; i <= n; i++) {
        const float t = float(i) / n, s = 1 - t;
        p.push_back(a1 * (s * s * s) + a2 * (3 * s * s * t) + b2 * (3 * s * t * t) + b1 * (t * t * t) - V3(0, slack * 4 * s * t * s * t * 4, 0));
    }
    p.push_back(b); p.push_back(b - out_b * 0.3f); return p;
}
```

- It begins 0.3 cm **inside** the port, so there is no gap to see.
- `straight` keeps it on the port's axis for the first stretch, as a stiff hose is.
- Between them it is a cubic Bezier, whose handles point the way the ports do.
- `slack` pulls the middle down. The factor is zero at both ends, and so is its slope, so the hose still leaves straight.

## The braid

Half the wires wind one way, half the other. `over` lifts each wire as it crosses the others, by a cosine of its angle, so that they weave.

The core and the wires are one set of `curves`. `tint` is 0 for the core and 1 for a wire, and the material makes one black and the other steel.

## Small truths

- Screws have their own angles. Nobody lines them up.
- The two boxes are one part in two colours, turned towards each other.
- This file has two nodes. The second is in a namespace of its own, because Arnold's macros define the same names each time.

## In the Arnold docs

[Curves](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shapes/arnold_user_guide_ac_shapes_ac_curves_html.html) · [Procedural API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__procedurals.html)
