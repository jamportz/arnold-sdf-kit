# settled

![A leather tray heaped with dice, a few spilled on the table](settled.jpg)

110 dice, dropped by a physics simulation and rendered where they came to rest. Placed by hand, a heap like this is hours of work and still looks placed.

```bash
python3 settle.py                                  # drops them again; settled.json is already here
python3 make.py draft && bash ../../lib/build.sh settled && bash ../../lib/render.sh settled
```

## Simulate in the renderer's units

[settle.py](settle.py) uses [MuJoCo](https://mujoco.org). Its world is set up in centimetres with y up, so gravity is 981 along −y:

```xml
<option gravity="0 -981 0" timestep="0.001" .../>
```

Nothing has to be converted afterwards, and that is where such pipelines usually go wrong.

## The same shapes in both

The tray's walls and floor are the same numbers in `settle.py` and `make.py`. The die is a box of exactly the size that is rendered. If the simulation has a simpler shape than the picture, things hover or sink.

It checks itself at the end, and prints how fast the fastest die still is and the deepest any two overlap. This run gave 0.05 cm/s and 0.05 mm.

It stops once everything is still. Stop early and the heap looks caught in mid-fall.

## From one to the other

`settled.json` holds a position and three axes for each die. They go straight into a matrix:

```python
m = matrix(d['at'], *d['axes'])
```

Both the die and the paint in its pips take that same matrix.

## The die

[`die`](node.cpp#L17-L21) is a box cut by a ball, which is how real dice get those corners. [`pips`](node.cpp#L6-L16) finds the face the point is nearest to, and the distance to its nearest spot. Opposite faces add up to seven.

The paint is a part of its own: a thin skin in each bowl that reaches a little into the solid.

## In the Arnold docs

[OpenPBR Surface](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/arnold_user_guide_ac_surface_shaders_ac_open_pbr_html.html)
