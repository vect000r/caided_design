# L-System: Branching Floor Lamps

The object class is a stylized standing lamp whose stem and branches form a
self-similar structure. The turtle L-system uses:

- `F`: draw a segment
- `+` / `-`: turn left or right
- `[`: save the current position and heading
- `]`: restore the saved position and heading

Starting from `X`, the rewrite rules expand `X` into a pair of branches and
drawable stems, while `F` doubles each stem. The seed is retained as a parameter
for deterministic future variation. Run:

```bash
python3 generate.py --seed 11 --iterations 4 --angle 24 --segment 12
```

The script writes `lamp.svg`. Increasing iterations creates a denser lamp frame,
and the angle controls branch spread.
