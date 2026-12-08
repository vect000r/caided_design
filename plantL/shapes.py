import math
import random
from dataclasses import dataclass, field

from .generator import add, cross, normalize, scale


@dataclass
class MeshBuilder:
    vertices: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    colors: list = field(default_factory=list)

    def vertex(self, position, color):
        self.vertices.append(position)
        self.colors.append((*color, 1.0))
        return len(self.vertices) - 1

    def face(self, *indices):
        self.faces.append(indices)

    def is_empty(self):
        return not self.faces


@dataclass(frozen=True)
class FoliageStyle:
    leaf_aspect: float
    leaf_color: tuple
    palette: tuple
    center_color: tuple
    leaf_segments: int = 6
    petal_segments: int = 5


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def shade(color, factor):
    return tuple(min(1.0, max(0.0, c * factor)) for c in color)


def place(origin, heading, left, up, x, y, z):
    return add(add(add(origin, scale(left, x)), scale(heading, y)), scale(up, z))


def surface(builder, origin, heading, left, up, length, width_at, fold, curl, color_at, segments):
    rows = []
    for k in range(segments + 1):
        t = k / segments
        y = t * length
        z_mid = -curl * length * t * t
        color = color_at(t)
        if k in (0, segments):
            rows.append((builder.vertex(place(origin, heading, left, up, 0.0, y, z_mid), color),))
            continue
        w = width_at(t)
        z_side = z_mid + fold * w
        rows.append(
            (
                builder.vertex(place(origin, heading, left, up, -w, y, z_side), color),
                builder.vertex(place(origin, heading, left, up, 0.0, y, z_mid), shade(color, 1.12)),
                builder.vertex(place(origin, heading, left, up, w, y, z_side), color),
            )
        )
    for a, b in zip(rows, rows[1:]):
        if len(a) == 1 and len(b) == 3:
            builder.face(a[0], b[0], b[1])
            builder.face(a[0], b[1], b[2])
        elif len(a) == 3 and len(b) == 3:
            builder.face(a[0], b[0], b[1], a[1])
            builder.face(a[1], b[1], b[2], a[2])
        elif len(a) == 3 and len(b) == 1:
            builder.face(a[0], b[0], a[1])
            builder.face(a[1], b[0], a[2])


def leaf_color(style, tone):
    warm = (0.30, 0.36, 0.04)
    base = lerp(style.leaf_color, warm, tone * 0.35)
    return shade(base, 0.8 + 0.4 * tone)


def add_leaf(builder, leaf, style):
    frame = leaf.frame
    length = leaf.size
    max_width = length * style.leaf_aspect * 0.5
    base_color = leaf_color(style, leaf.tone)

    def width_at(t):
        return max_width * math.sin(math.pi * t ** 0.75)

    def color_at(t):
        return shade(base_color, 0.85 + 0.3 * t)

    surface(
        builder,
        frame.position,
        frame.heading,
        frame.left,
        frame.up,
        length,
        width_at,
        0.25,
        0.18 + 0.12 * leaf.tone,
        color_at,
        style.leaf_segments,
    )


def petal_color(style, tone):
    palette = style.palette
    index = int(tone * len(palette)) % len(palette)
    fraction = tone * len(palette) - int(tone * len(palette))
    neighbour = palette[(index + 1) % len(palette)]
    return lerp(palette[index], neighbour, fraction * 0.25)


def add_flower_center(builder, origin, heading, left, up, radius, height, color, ring=10):
    apex = builder.vertex(add(origin, scale(heading, height)), shade(color, 0.7))
    ring_indices = []
    for i in range(ring):
        angle = 2.0 * math.pi * i / ring
        offset = add(scale(left, math.cos(angle) * radius), scale(up, math.sin(angle) * radius))
        ring_indices.append(builder.vertex(add(add(origin, offset), scale(heading, height * 0.35)), color))
    bottom = builder.vertex(add(origin, scale(heading, -height * 0.3)), shade(color, 0.5))
    for i in range(ring):
        a = ring_indices[i]
        b = ring_indices[(i + 1) % ring]
        builder.face(apex, a, b)
        builder.face(bottom, b, a)


def add_flower(builder, flower, style):
    frame = flower.frame
    heading = normalize(frame.heading)
    left = frame.left
    up = frame.up
    size = flower.size
    color = petal_color(style, flower.tone)
    rng = random.Random(int(flower.tone * 1_000_000))
    center_radius = size * 0.22
    add_flower_center(builder, frame.position, heading, left, up, center_radius, size * 0.14, style.center_color)
    for layer in range(flower.layers):
        cup = math.radians(18.0 + 28.0 * layer)
        length = size * (1.0 - 0.28 * layer)
        offset = math.pi / flower.petals * layer
        layer_color = shade(color, 1.0 - 0.15 * layer)
        for i in range(flower.petals):
            phi = 2.0 * math.pi * i / flower.petals + offset + rng.uniform(-0.12, 0.12)
            radial = add(scale(left, math.cos(phi)), scale(up, math.sin(phi)))
            petal_heading = normalize(add(scale(radial, math.cos(cup)), scale(heading, math.sin(cup))))
            petal_left = normalize(cross(heading, radial))
            petal_up = cross(petal_heading, petal_left)
            petal_width = length * 0.5 * min(0.9, 2.4 / flower.petals + 0.15)
            origin = add(frame.position, scale(radial, center_radius * 0.4))

            def width_at(t, petal_width=petal_width):
                return petal_width * math.sin(math.pi * t) ** 0.55

            def color_at(t, layer_color=layer_color):
                return lerp(lerp(style.center_color, layer_color, 0.55), layer_color, min(1.0, t * 2.2))

            surface(
                builder,
                origin,
                petal_heading,
                petal_left,
                petal_up,
                length,
                width_at,
                0.12,
                -0.18 + rng.uniform(-0.06, 0.06),
                color_at,
                style.petal_segments,
            )


def build_foliage(plant, style):
    leaves = MeshBuilder()
    flowers = MeshBuilder()
    for leaf in plant.leaves:
        add_leaf(leaves, leaf, style)
    for flower in plant.flowers:
        add_flower(flowers, flower, style)
    return leaves, flowers


def garden_layout(count, area, seed):
    if count <= 1:
        return [(0.0, 0.0, 0.0)]
    rng = random.Random(seed * 31 + 5)
    columns = math.ceil(math.sqrt(count))
    rows = math.ceil(count / columns)
    cell = area / columns
    origin_x = -cell * (columns - 1) / 2.0
    origin_y = -cell * (rows - 1) / 2.0
    positions = []
    for index in range(count):
        column = index % columns
        row = index // columns
        x = origin_x + column * cell + rng.uniform(-0.3, 0.3) * cell
        y = origin_y + row * cell + rng.uniform(-0.3, 0.3) * cell
        positions.append((x, y, rng.uniform(0.0, 2.0 * math.pi)))
    return positions
