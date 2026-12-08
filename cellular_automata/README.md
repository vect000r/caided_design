# Cellular Automata: Organic Room Layouts

The object class is a 2D plan whose cells are either wall or open space. The
automaton starts with a random noisy fill and repeatedly applies a local rule:

- an empty cell becomes a wall at or above the birth threshold;
- a wall remains a wall at or above the survival threshold;
- otherwise, the cell becomes open space.

Neighbor counts include the eight surrounding cells. The default rule uses 5
neighbors for birth and 4 for survival. Seed and initial fill control the
starting arrangement; steps control how smoothed the resulting layout becomes.
Run:

```bash
python3 generate.py --seed 42 --width 50 --height 36 --steps 6
```

The script writes `layout.svg` for viewing and `layout.csv` for further
processing. In the CSV, `1` represents wall and `0` represents open space.
