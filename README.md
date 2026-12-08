# Generative Design Tools

This directory contains three independent Python algorithms for generating classes
of 2D architectural objects.

| Tool | Object class | Generated artifact |
|---|---|---|
| [`shape_grammar`](shape_grammar/) | Modular building facades | SVG |
| [`l_system`](l_system/) | Branching floor lamps | SVG |
| [`cellular_automata`](cellular_automata/) | Organic room layouts | SVG and CSV |
| [`plantL`](plantL/) | Plants and flowers (stochastic 3D L-system) | Blender geometry (curves + meshes) |

Each 2D implementation uses only the Python standard library and writes its output
beside the script unless an output path is supplied. Run `python3 <tool>/generate.py --help`
for options.

`plantL` is different: it is a Blender add-on that generates 3D geometry directly in a
Blender scene. Its generator core is still plain Python; see [`plantL/README.md`](plantL/README.md)
and the Polish report [`plantL/RAPORT.html`](plantL/RAPORT.html).
