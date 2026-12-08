import math
import random
from dataclasses import dataclass, field

MAX_SYMBOLS = 250_000
DRAW_SYMBOLS = frozenset("F")
BRANCH_OPEN = "["
BRANCH_CLOSE = "]"


class GrammarError(ValueError):
    pass


class GrammarTooLarge(GrammarError):
    pass


@dataclass(frozen=True)
class Grammar:
    axiom: str
    rules: dict
    terminal: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TurtleSettings:
    angle: float = 25.0
    roll_angle: float = 137.5
    segment_length: float = 0.1
    length_decay: float = 0.9
    base_width: float = 0.02
    branch_width_ratio: float = 0.7
    segment_taper: float = 0.97
    min_width: float = 0.0015
    tropism: float = 0.0
    wiggle: float = 6.0
    leaf_size: float = 0.08
    leaf_width_scaling: float = 0.0
    flower_size: float = 0.06
    petal_count: int = 6
    variation: float = 0.5


@dataclass
class Frame:
    position: tuple
    heading: tuple
    left: tuple
    up: tuple


@dataclass
class Leaf:
    frame: Frame
    size: float
    tone: float


@dataclass
class Flower:
    frame: Frame
    size: float
    petals: int
    tone: float
    layers: int


@dataclass
class PlantData:
    branches: list
    leaves: list
    flowers: list
    commands: str

    def segment_count(self):
        return sum(len(branch) - 1 for branch in self.branches)

    def bounds(self):
        points = [point[:3] for branch in self.branches for point in branch]
        points += [leaf.frame.position for leaf in self.leaves]
        points += [flower.frame.position for flower in self.flowers]
        if not points:
            return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
        low = tuple(min(p[i] for p in points) for i in range(3))
        high = tuple(max(p[i] for p in points) for i in range(3))
        return low, high


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def normalize(a):
    length = math.sqrt(dot(a, a))
    if length < 1e-12:
        return a
    return scale(a, 1.0 / length)


def rotate(vector, axis, degrees):
    radians = math.radians(degrees)
    c = math.cos(radians)
    s = math.sin(radians)
    return add(
        add(scale(vector, c), scale(cross(axis, vector), s)),
        scale(axis, dot(axis, vector) * (1.0 - c)),
    )


def is_balanced(commands):
    depth = 0
    for symbol in commands:
        if symbol == BRANCH_OPEN:
            depth += 1
        elif symbol == BRANCH_CLOSE:
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def validate_grammar(grammar):
    if not grammar.axiom:
        raise GrammarError("Axiom is empty")
    successors = [grammar.axiom]
    for symbol, productions in grammar.rules.items():
        if len(symbol) != 1:
            raise GrammarError(f"Rule predecessor {symbol!r} must be one symbol")
        if not productions:
            raise GrammarError(f"Rule {symbol!r} has no productions")
        for weight, successor in productions:
            if weight <= 0:
                raise GrammarError(f"Rule {symbol!r} has a non-positive weight")
            successors.append(successor)
    successors.extend(grammar.terminal.values())
    for successor in successors:
        if not is_balanced(successor):
            raise GrammarError(f"Unbalanced brackets in {successor!r}")


def choose_production(productions, rng, variation):
    if len(productions) == 1 or rng.random() >= variation:
        return productions[0][1]
    total = sum(weight for weight, _ in productions)
    pick = rng.random() * total
    for weight, successor in productions:
        pick -= weight
        if pick <= 0:
            return successor
    return productions[-1][1]


def rewrite(grammar, iterations, seed, variation=1.0, max_symbols=MAX_SYMBOLS):
    validate_grammar(grammar)
    rng = random.Random(seed)
    commands = grammar.axiom
    for _ in range(iterations):
        parts = []
        size = 0
        for symbol in commands:
            productions = grammar.rules.get(symbol)
            successor = choose_production(productions, rng, variation) if productions else symbol
            parts.append(successor)
            size += len(successor)
            if size > max_symbols:
                raise GrammarTooLarge(
                    f"L-system exceeds {max_symbols} symbols; lower iterations"
                )
        commands = "".join(parts)
    if grammar.terminal:
        commands = "".join(grammar.terminal.get(symbol, symbol) for symbol in commands)
    if len(commands) > max_symbols:
        raise GrammarTooLarge(f"L-system exceeds {max_symbols} symbols; lower iterations")
    return commands


class Turtle:
    def __init__(self, settings, seed):
        self.settings = settings
        self.rng = random.Random(seed * 7919 + 17)
        self.position = (0.0, 0.0, 0.0)
        self.heading = (0.0, 0.0, 1.0)
        self.left = (1.0, 0.0, 0.0)
        self.up = cross(self.heading, self.left)
        self.width = settings.base_width
        self.depth = 0
        self.stack = []
        self.spline = [self.point()]
        self.branches = []
        self.leaves = []
        self.flowers = []

    def point(self):
        return (*self.position, self.width)

    def jitter(self, amount):
        return 1.0 + self.settings.variation * amount * self.rng.uniform(-1.0, 1.0)

    def frame(self):
        return Frame(self.position, self.heading, self.left, self.up)

    def yaw(self, degrees):
        self.heading = rotate(self.heading, self.up, degrees)
        self.left = rotate(self.left, self.up, degrees)

    def pitch(self, degrees):
        self.heading = rotate(self.heading, self.left, degrees)
        self.up = rotate(self.up, self.left, degrees)

    def roll(self, degrees):
        self.left = rotate(self.left, self.heading, degrees)
        self.up = rotate(self.up, self.heading, degrees)

    def orthonormalize(self):
        self.heading = normalize(self.heading)
        self.left = normalize(add(self.left, scale(self.heading, -dot(self.left, self.heading))))
        self.up = cross(self.heading, self.left)

    def apply_tropism(self):
        strength = self.settings.tropism
        if strength == 0.0:
            return
        bend = scale((0.0, 0.0, -1.0), strength)
        self.heading = normalize(add(self.heading, bend))
        self.orthonormalize()

    def forward(self):
        settings = self.settings
        wiggle = settings.wiggle * settings.variation
        if wiggle > 0.0:
            self.yaw(self.rng.uniform(-wiggle, wiggle))
            self.pitch(self.rng.uniform(-wiggle, wiggle))
        self.apply_tropism()
        length = settings.segment_length * (settings.length_decay ** self.depth) * self.jitter(0.3)
        self.position = add(self.position, scale(self.heading, length))
        self.width = max(settings.min_width, self.width * settings.segment_taper)
        self.spline.append(self.point())

    def open_branch(self):
        self.stack.append(
            (self.position, self.heading, self.left, self.up, self.width, self.depth, self.spline)
        )
        self.depth += 1
        self.width = max(self.settings.min_width, self.width * self.settings.branch_width_ratio)
        self.spline = [self.point()]

    def close_branch(self):
        if not self.stack:
            raise GrammarError("Unmatched closing bracket")
        self.finish_spline()
        (
            self.position,
            self.heading,
            self.left,
            self.up,
            self.width,
            self.depth,
            self.spline,
        ) = self.stack.pop()

    def finish_spline(self):
        if len(self.spline) >= 2:
            self.branches.append(self.spline)

    def add_leaf(self):
        self.roll(self.rng.uniform(-40.0, 40.0) * self.settings.variation)
        settings = self.settings
        if settings.leaf_width_scaling > 0.0:
            falloff = (self.width / settings.base_width) ** settings.leaf_width_scaling
        else:
            falloff = 0.93 ** self.depth
        size = settings.leaf_size * falloff * self.jitter(0.35)
        self.leaves.append(Leaf(self.frame(), size, self.rng.random()))

    def add_flower(self):
        settings = self.settings
        size = settings.flower_size * self.jitter(0.3)
        spread = round(settings.variation * 2)
        petals = max(3, settings.petal_count + self.rng.randint(-spread, spread))
        layers = 2 if self.rng.random() < 0.25 * settings.variation + 0.1 else 1
        self.flowers.append(Flower(self.frame(), size, petals, self.rng.random(), layers))

    def turn(self, action, sign):
        settings = self.settings
        base = settings.roll_angle if action == "roll" else settings.angle
        degrees = sign * base * self.jitter(0.15 if action == "roll" else 0.35)
        getattr(self, action)(degrees)

    def run(self, commands):
        actions = {
            "F": self.forward,
            "+": lambda: self.turn("yaw", 1.0),
            "-": lambda: self.turn("yaw", -1.0),
            "&": lambda: self.turn("pitch", 1.0),
            "^": lambda: self.turn("pitch", -1.0),
            "/": lambda: self.turn("roll", 1.0),
            "\\": lambda: self.turn("roll", -1.0),
            "|": lambda: self.yaw(180.0),
            "!": self.thin,
            BRANCH_OPEN: self.open_branch,
            BRANCH_CLOSE: self.close_branch,
            "L": self.add_leaf,
            "K": self.add_flower,
        }
        for symbol in commands:
            action = actions.get(symbol)
            if action is not None:
                action()
        if self.stack:
            raise GrammarError("Unmatched opening bracket")
        self.finish_spline()
        return PlantData(self.branches, self.leaves, self.flowers, commands)

    def thin(self):
        self.width = max(self.settings.min_width, self.width * 0.8)


def interpret(commands, settings, seed):
    return Turtle(settings, seed).run(commands)


def generate(grammar, iterations, settings, seed):
    commands = rewrite(grammar, iterations, seed, settings.variation)
    return interpret(commands, settings, seed)
