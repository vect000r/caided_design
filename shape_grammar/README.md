# Shape Grammar: Modular Building Facades

The object class is a street-facing building facade composed of repeated bays.
The algorithm starts with a rectangular facade and applies two rewrite rules:

1. **Subdivision rule:** split the facade into `floors × bays` rectangular units.
2. **Detail rule:** replace each unit with a balcony, window, or brise-soleil shape.
   The first-row units additionally receive a door, representing a ground-floor rewrite.

The seed controls deterministic rule choices. Run:

```bash
python3 generate.py --seed 7 --floors 5 --bays 6
```

The script writes `facade.svg`. Typical design parameters are floor count, bay
count, and seed.
