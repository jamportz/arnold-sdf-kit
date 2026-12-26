# light-mixer

![One render, relit four ways](light-mixer.jpg)

Four pictures, one render. Light adds up, so if each lamp's share is kept in its own layer, the lamps can be changed after the render is done.

```bash
cd ../first-part && python3 make.py draft && bash ../../lib/render.sh first-part
cd ../light-mixer && python3 mix.py ../first-part/out/first-part.exr evening.jpg window=0.2 sun=1.4:ff9a50 strip=2:6090ff
```

## Keep the layers

[`lamp`](../../lib/usdkit.py#L119-L125) puts every lamp in a light group of its own name, with one attribute:

```python
put(l.GetPrim(), 'primvars:arnold:aov', name)
```

[`render`](../../lib/usdkit.py#L157-L173) then asks for a layer called `RGBA_window`, `RGBA_sun` and so on. Arnold's denoiser cleans each one too, and adds `_dn` to its name.

## Add them up

[mix.py](mix.py) multiplies each layer and adds them:

```python
total = total + rgb(L, 'RGBA_' + lamp) * much * c
```

Do this in **linear light, before the view transform**. After it, the numbers no longer add.

A colour changes only the hue: it is scaled to keep the lamp's brightness, so you can try colours without the exposure moving.

## What it can't do

It can't move a lamp or make it larger. It also can't add light where a lamp had none: a layer that was black stays black.

## In the Arnold docs

[Lights](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_lights_html.html) · [AOVs](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-output-aovs/arnold_user_guide_ac_output_aovs_ac_aovs_html.html)
