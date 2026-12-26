# Samples, denoising, colour and size

## Samples

[`render`](../lib/usdkit.py#L157-L173) sets one sample for each kind of bounce and lets the camera samples do the work, adaptively. Every camera ray then also improves edges, blur and texture.

| | `draft` | Final | 8K |
|---|---|---|---|
| `AA_samples` | 2 | 3 | 2 |
| `AA_samples_max` | 6 | 12 | 5 |
| `AA_adaptive_threshold` | 0.06 | 0.03 | 0.05 |
| `GI_diffuse_samples` and the others | 1 | 1 | 1 |

An 8K picture has so many pixels that each needs fewer samples. The 8K column rendered an earlier project. The recipes here haven't been rendered at 8K.

Glass needs depth as well: `GI_transmission_depth` of 24 or more, or the middle goes black.

## Denoising

`imager_denoiser_oidn` runs in Arnold and writes a denoised copy of every colour layer beside the original, with `_dn` on its name. The light groups get one each.

If speckles survive it, the pixel filter may be the cause: a wide one spreads each noisy sample over its neighbours. Use `render(..., filter='box_filter', width=1.0)`.

The denoiser needs memory at the very end. A job can report success with the denoiser out of memory, so look for `out of memory` in the log.

## Colour

Scenes are linear Rec.709. [`develop.py`](../lib/develop.py) views them through ACES 2.0, or AgX with `VIEW=agx`. Line drawings want `VIEW=plain`, or white paper turns grey.

`-dw` and `-dp` in `render.sh` switch off kick's window and progressive passes, so it goes straight to the last quality.

## Light

In the Arnold docs: [Lights](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_lights_html.html) · [AOVs](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-output-aovs/arnold_user_guide_ac_output_aovs_ac_aovs_html.html)

[`studio`](../lib/usdkit.py#L128-L133) mixes one large soft source and one small hard one, with a strip behind. The soft one gives long highlights, the hard one draws edges, and the strip parts the subject from the background. `scale` sizes the whole set to the subject.

## Speed

- Render draft sizes. Most decisions need a small picture.
- `parallel_init`, which `KIT_PARALLEL` sets, lets Arnold open procedurals at the same time.
- `KIT_CACHE=/some/folder` keeps finished meshes between renders.
- On a machine someone is using: `render.sh NAME scene -t 8` leaves them the other cores. On Linux put `nice -n 10` in front.
- For film, change `AA_seed` on every frame, or the noise stands still like dirt on the lens.
