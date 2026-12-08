from dataclasses import dataclass, replace

from .generator import BRANCH_CLOSE, BRANCH_OPEN, Grammar, GrammarError, TurtleSettings, generate, is_balanced, validate_grammar
from .presets import FLOWER_CENTER_COLOR, PALETTES, PRESETS
from .shapes import FoliageStyle, build_foliage


@dataclass(frozen=True)
class PlantRequest:
    preset: str
    seed: int
    iterations: int
    variation: float
    settings: TurtleSettings
    leaf_aspect: float
    palette: str
    grammar: Grammar = None


def default_request(preset_key, seed=1, variation=0.5, palette="MEADOW"):
    preset = PRESETS[preset_key]
    settings = TurtleSettings(
        angle=preset.angle,
        roll_angle=preset.roll_angle,
        segment_length=preset.segment_length,
        length_decay=preset.length_decay,
        base_width=preset.base_width,
        branch_width_ratio=preset.branch_width_ratio,
        segment_taper=preset.segment_taper,
        tropism=preset.tropism,
        wiggle=preset.wiggle,
        leaf_size=preset.leaf_size,
        leaf_width_scaling=preset.leaf_width_scaling,
        flower_size=preset.flower_size,
        petal_count=preset.petal_count,
        variation=variation,
    )
    return PlantRequest(preset_key, seed, preset.iterations, variation, settings, preset.leaf_aspect, palette)


def with_seed(request, seed):
    return replace(request, seed=seed)


def foliage_style(request):
    preset = PRESETS[request.preset]
    return FoliageStyle(
        leaf_aspect=request.leaf_aspect,
        leaf_color=preset.leaf_color,
        palette=tuple(PALETTES[request.palette][1]),
        center_color=FLOWER_CENTER_COLOR,
    )


def build_plant(request):
    grammar = request.grammar or PRESETS[request.preset].grammar
    settings = replace(request.settings, variation=request.variation)
    plant = generate(grammar, request.iterations, settings, request.seed)
    leaves, flowers = build_foliage(plant, foliage_style(request))
    return plant, leaves, flowers


@dataclass(frozen=True)
class GrammarRow:
    symbol: str
    successor: str
    weight: float = 1.0
    terminal: bool = False
    enabled: bool = True


def grammar_rows(grammar):
    rows = [
        GrammarRow(symbol, successor, weight)
        for symbol, productions in grammar.rules.items()
        for weight, successor in productions
    ]
    rows += [GrammarRow(symbol, successor, 1.0, True) for symbol, successor in grammar.terminal.items()]
    return rows


def compact(text):
    return "".join(text.split())


def grammar_from_rows(axiom, rows):
    rules = {}
    terminal = {}
    for number, row in enumerate(rows, start=1):
        if not row.enabled:
            continue
        symbol = compact(row.symbol)
        successor = compact(row.successor)
        if len(symbol) != 1:
            raise GrammarError(f"Rule {number}: predecessor must be exactly one symbol")
        if symbol in (BRANCH_OPEN, BRANCH_CLOSE):
            raise GrammarError(f"Rule {number}: brackets cannot be rewritten")
        if not is_balanced(successor):
            raise GrammarError(f"Rule {number}: unbalanced brackets in {successor!r}")
        if row.terminal:
            if symbol in terminal:
                raise GrammarError(f"Rule {number}: second final rule for {symbol!r}")
            terminal[symbol] = successor
            continue
        if row.weight <= 0:
            raise GrammarError(f"Rule {number}: weight must be positive")
        rules.setdefault(symbol, []).append((row.weight, successor))
    if not is_balanced(compact(axiom)):
        raise GrammarError("Axiom: unbalanced brackets")
    grammar = Grammar(compact(axiom), rules, terminal)
    validate_grammar(grammar)
    return grammar
