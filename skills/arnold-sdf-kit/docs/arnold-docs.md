# Arnold's own documentation

These recipes show one way to do things. Autodesk's documentation says what everything does.

| Page | What it is for |
|---|---|
| [Arnold Help](https://help.autodesk.com/view/ARNOL/ENU/) | Everything starts here |
| [What's new](https://help.autodesk.com/view/ARNOL/ENU/?guid=arnold_user_guide_ac_whats_new_html) | What each version added |
| [Getting started with kick](https://help.autodesk.com/view/MAYAUL/2025/ENU/?guid=arnold_for_maya_kick_am_Getting_Started_With_Kick_html) | The command line that `render.sh` runs |
| [OpenPBR Surface](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/arnold_user_guide_ac_surface_shaders_ac_open_pbr_html.html) | The surface every material here uses |
| [OpenPBR specification](https://academysoftwarefoundation.github.io/OpenPBR/) | What each parameter means, and why |
| [All shaders](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_shading_html.html) | The full list, with user data and conversion nodes |
| [Nested dielectrics](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-standard-surface/ac-transmission/arnold_user_guide_ac_transmission_ac_nested_dielectrics_html.html) | Priorities, with diagrams |
| [OSL shaders](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/arnold_user_guide_ac_shading_ac_osl_shaders_html.html) | Loading and writing them |
| [OSL language](https://open-shading-language.readthedocs.io/) | The language itself |
| [Toon](https://help.autodesk.com/view/ARNOL/ENU/?guid=arnold_user_guide_ac_surface_shaders_ac_toon_html) | Line and cel shading |
| [Toon edges and the contour filter](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-toon/arnold_user_guide_ac_toon_ac_toon_edge_html.html) | Where lines are drawn |
| [Curves](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shapes/arnold_user_guide_ac_shapes_ac_curves_html.html) | Ribbon and thick, and when to use each |
| [Lights](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_lights_html.html) | Lamps and their samples |
| [AOVs](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-output-aovs/arnold_user_guide_ac_output_aovs_ac_aovs_html.html) | Layers, and which ones add up to the picture |
| [Arnold USD](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_intro_usd_html.html) | How USD prims become Arnold nodes |
| [arnold-usd source](https://github.com/Autodesk/arnold-usd) | The code that reads USD, with a large set of test scenes |
| [The .ass format](https://help.autodesk.com/view/ARNOL/ENU/?guid=arnold_user_guide_ac_scene_source_html) | Arnold's own scene format |
| [Procedural API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__procedurals.html) | `procedural_init` and the rest |
| [Node API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__nodes.html) | `AiNode`, `AiNodeSet...`, `AiNodeDeclare` |
| [GPU: supported features and limits](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-rendering/ac-arnold-gpu/arnold_user_guide_ac_arnold_gpu_ac_features_limitations_html.html) | What runs on a GPU. The recipes have only been run on a CPU |

The installed version is the last word on names and defaults:

```bash
kick -nodes                              # every node
kick -info openpbr_surface               # its parameters and defaults
kick -info openpbr_surface.fuzz_weight   # one of them, with its range
```

The links were checked on 26 December 2026. If one has moved, search from Arnold Help.
