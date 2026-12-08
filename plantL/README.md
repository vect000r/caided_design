# PlantL – Stochastic L-System Plants

A Blender add-on that grows plants and flowers from stochastic 3D L-systems.
Every plant is driven by a seed, so results are reproducible, while weighted rule
choice, turtle jitter, phyllotactic roll and tropism keep plants from looking alike.

![Wildflower](docs/wildflower.png)

## Plants

| Preset | Description |
|---|---|
| Wildflower | Slender meadow flower with a leaf rosette and branching flower stalks |
| Flowering bush | Low, dense shrub with many leafy stems and small blossoms |
| Small tree | Young tree with a straight trunk and a leafy, spreading crown |
| Fern | Rosette of arching fronds with alternating leaflets |

## Install

Build the extension and install it with *Edit → Preferences → Get Extensions → Install from Disk*
(or drag the zip into Blender):

```bash
plantL/scripts/run.sh build
```

The zip lands in `plantL/dist/`. Blender 4.2 or newer is required; the add-on is tested on 5.2.
It also works as a legacy add-on (the package contains `bl_info`).

## Use

Open the 3D View sidebar (`N`) and pick the **PlantL** tab.

- **Plant** loads a preset and its default parameters.
- **Seed** / **New Seed** picks a different, reproducible plant.
- **Variation** (0–1) controls all randomness: 0 always takes the first production and
  disables jitter, 1 uses fully weighted random productions and maximal jitter.
- **Count** and **Area** scatter several plants with consecutive seeds.
- **Live update** regenerates on every parameter change.
- **Growth** and **Stems, Leaves and Flowers** expose the remaining parameters.
- **Grammar** is an editor for the L-system itself (see below).

Generated objects live in the `PlantL` collection. Regenerating or clearing only removes
objects created by PlantL.

## Grammar

| Symbol | Meaning |
|---|---|
| `F` | Draw a segment and move forward |
| `+` `-` | Yaw by the branch angle |
| `&` `^` | Pitch by the branch angle |
| `/` `\` | Roll by the divergence angle |
| `\|` | Turn around |
| `!` | Make the stem thinner |
| `[` `]` | Push / pop turtle state (start / end a branch) |
| `L` | Leaf |
| `K` | Flower |

Other letters (`A`, `B`, `P`) are growth points rewritten by weighted productions;
after the last iteration terminal rules turn them into leaves or flowers.

### Editing grammars in Blender

Open **PlantL → Grammar** and press **Edit Grammar** (choosing a plant preset loads its grammar too).

- **Axiom** is the start string.
- Each row is one production: enable checkbox, predecessor symbol, successor, weight.
  Rows marked **Final** (`⇒`) are applied once after the last iteration.
- `+` / `−` add or remove a rule, the arrows reorder rules. The first rule of a symbol is
  its canonical rule, used every time when **Variation** is 0.
- The box below the list edits the selected rule with a full-width successor field.
- The footer shows whether the grammar is the preset's or a custom one, **Reset** restores the
  preset, and the expanded string length or the exact validation error (with rule number).
- **Symbol reference** lists what each turtle symbol does.

Grammars are stored in the scene, so they are saved with the `.blend` file.
**Reset Parameters** in *Growth* restores numeric parameters only and keeps an edited grammar.

## Development

```bash
plantL/scripts/run.sh test      # unit tests + headless Blender integration test
plantL/scripts/run.sh render    # preview renders into plantL/docs
plantL/scripts/run.sh demo      # build plantL/docs/demo.blend
plantL/scripts/run.sh open      # open the demo in Blender with the add-on loaded from this folder
plantL/scripts/run.sh build     # build plantL/dist/plantl-1.0.0.zip
plantL/scripts/run.sh install   # build and install/update the extension in your Blender profile
```

`generator.py`, `shapes.py`, `presets.py` and `pipeline.py` are plain Python and can be
tested without Blender. `geometry.py` and `ui.py` contain all Blender-specific code.
A Polish project report is in [`RAPORT.html`](RAPORT.html).
