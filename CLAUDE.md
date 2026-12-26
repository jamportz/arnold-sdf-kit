# Working on this repository

To **use** the recipes, read `skills/arnold-sdf-kit/SKILL.md`. This file is for changing them.

- `skills/arnold-sdf-kit/` is what people install. It must stand alone: nothing in it may depend on files outside it.
- After any change to code: `python3 tests/check_docs.py --fix`. It moves the line links and copies code into the docs. Then read what it changed.
- After a change to `mesh.h` or `sdf.h`: build and run `tests/mesh_test.cpp`. Its first lines say how. It needs no Arnold.
- After a change to a recipe: render it in Arnold and look at the picture. Say in the README if you couldn't.
- A recipe is one idea, under 100 lines a file, readable by someone new. If a line needs a clever trick, say why.
- `examples/white-table` holds whole shots, so the 100-line rule doesn't apply there. After changing one, write a scene with `render.py NAME FRAME --scene` before and after, and compare.
- Numbers in the docs were measured. Measure again or leave them out.
- Commit the `.usda` files, so that a scene can be rendered without Python.
- `claude plugin validate .` checks the plugin files.
- `docs/` is the web page, one HTML file served by GitHub Pages from the `main` branch. Its opening uses the formulas of `sdf.h`, written again in JavaScript: change both together.
- `docs/video/` holds the white-table clips and their moving previews. The pages link to them by full address, so that the skill stays small.
