from dataclasses import dataclass

from .generator import Grammar


@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    description: str
    grammar: Grammar
    iterations: int
    angle: float
    roll_angle: float
    segment_length: float
    length_decay: float
    base_width: float
    branch_width_ratio: float
    segment_taper: float
    tropism: float
    wiggle: float
    leaf_size: float
    leaf_aspect: float
    leaf_width_scaling: float
    flower_size: float
    petal_count: int
    stem_color: tuple
    leaf_color: tuple


WILDFLOWER = Preset(
    key="WILDFLOWER",
    label="Wildflower",
    description="Slender meadow flower with a leaf rosette and branching flower stalks",
    grammar=Grammar(
        axiom="/[&&L]/[&&L]/[&&L]/[&&L]/[&&L]/[&&L]A",
        rules={
            "A": [
                (0.40, "F/[&B]F!A"),
                (0.30, "F/[&L]/[&B]A"),
                (0.30, "F/[&L]FA"),
            ],
            "B": [
                (0.45, "F/[&L]FB"),
                (0.35, "F[+B]/[-B]"),
                (0.20, "FB"),
            ],
        },
        terminal={"A": "FK", "B": "FK"},
    ),
    iterations=7,
    angle=30.0,
    roll_angle=137.5,
    segment_length=0.07,
    length_decay=0.85,
    base_width=0.008,
    branch_width_ratio=0.75,
    segment_taper=0.96,
    tropism=-0.02,
    wiggle=5.0,
    leaf_size=0.12,
    leaf_aspect=0.26,
    leaf_width_scaling=0.0,
    flower_size=0.065,
    petal_count=6,
    stem_color=(0.12, 0.30, 0.06),
    leaf_color=(0.10, 0.32, 0.05),
)

FLOWERING_BUSH = Preset(
    key="FLOWERING_BUSH",
    label="Flowering bush",
    description="Low, dense shrub with many leafy stems and small blossoms",
    grammar=Grammar(
        axiom="[&A]/[&A]/[&A]/[&A]/[&A]/[&A]",
        rules={
            "A": [
                (0.40, "F[&B]/[&B]/A"),
                (0.35, "F[&L]/[&B]A"),
                (0.25, "FF/[&L]A"),
            ],
            "B": [
                (0.50, "F[&L][^L]B"),
                (0.30, "F[+B][-B]"),
                (0.20, "F[&L]K"),
            ],
        },
        terminal={"A": "[&L]FK", "B": "[&L]K"},
    ),
    iterations=5,
    angle=28.0,
    roll_angle=137.5,
    segment_length=0.09,
    length_decay=0.85,
    base_width=0.011,
    branch_width_ratio=0.7,
    segment_taper=0.94,
    tropism=0.0,
    wiggle=7.0,
    leaf_size=0.075,
    leaf_aspect=0.45,
    leaf_width_scaling=0.0,
    flower_size=0.04,
    petal_count=5,
    stem_color=(0.16, 0.16, 0.06),
    leaf_color=(0.06, 0.24, 0.05),
)

SMALL_TREE = Preset(
    key="SMALL_TREE",
    label="Small tree",
    description="Young tree with a straight trunk and a leafy, spreading crown",
    grammar=Grammar(
        axiom="FFA",
        rules={
            "A": [
                (0.50, "[&FLA]/[&FLA]/[&FLA]"),
                (0.30, "[&FLA]/[&FLA]"),
                (0.20, "F[&FLA]/[&FLA]/[&FLA]"),
            ],
        },
        terminal={"A": "[&L]/[&L]/[&L]"},
    ),
    iterations=6,
    angle=30.0,
    roll_angle=137.5,
    segment_length=0.28,
    length_decay=0.82,
    base_width=0.06,
    branch_width_ratio=0.72,
    segment_taper=0.86,
    tropism=0.03,
    wiggle=6.0,
    leaf_size=0.11,
    leaf_aspect=0.5,
    leaf_width_scaling=0.0,
    flower_size=0.0,
    petal_count=5,
    stem_color=(0.16, 0.10, 0.05),
    leaf_color=(0.09, 0.28, 0.04),
)

FERN = Preset(
    key="FERN",
    label="Fern",
    description="Rosette of arching fronds with alternating leaflets, no flowers",
    grammar=Grammar(
        axiom="[&P]/[&P]/[&P]/[&P]/[&P]/[&P]/[&P]/[&P]/[&P]",
        rules={
            "P": [
                (0.60, "F[+L][-L]P"),
                (0.25, "F[+L]P"),
                (0.15, "F[-L]P"),
            ],
        },
        terminal={"P": "F[+L][-L]L"},
    ),
    iterations=12,
    angle=42.0,
    roll_angle=137.5,
    segment_length=0.05,
    length_decay=1.0,
    base_width=0.006,
    branch_width_ratio=1.0,
    segment_taper=0.94,
    tropism=0.035,
    wiggle=3.0,
    leaf_size=0.15,
    leaf_aspect=0.3,
    leaf_width_scaling=0.6,
    flower_size=0.0,
    petal_count=5,
    stem_color=(0.10, 0.22, 0.04),
    leaf_color=(0.07, 0.30, 0.06),
)

PRESETS = {preset.key: preset for preset in (WILDFLOWER, FLOWERING_BUSH, SMALL_TREE, FERN)}

PALETTES = {
    "MEADOW": (
        "Meadow",
        [(0.80, 0.08, 0.10), (0.95, 0.75, 0.10), (0.55, 0.20, 0.75), (0.95, 0.95, 0.92), (0.20, 0.35, 0.90)],
    ),
    "SUNSET": (
        "Sunset",
        [(0.95, 0.35, 0.05), (0.90, 0.10, 0.20), (0.98, 0.65, 0.15), (0.75, 0.05, 0.35)],
    ),
    "PASTEL": (
        "Pastel",
        [(0.95, 0.65, 0.75), (0.75, 0.70, 0.95), (0.98, 0.92, 0.70), (0.70, 0.90, 0.85)],
    ),
    "DREAM": (
        "Dream",
        [(0.30, 0.10, 0.95), (0.05, 0.75, 0.85), (0.95, 0.10, 0.70), (0.60, 0.95, 0.20)],
    ),
}

FLOWER_CENTER_COLOR = (0.95, 0.70, 0.05)
