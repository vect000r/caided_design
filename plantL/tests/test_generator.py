import math
import unittest

from plantL.generator import (
    Grammar,
    GrammarError,
    GrammarTooLarge,
    TurtleSettings,
    generate,
    interpret,
    is_balanced,
    rewrite,
)
from dataclasses import replace

from plantL.pipeline import GrammarRow, build_plant, default_request, grammar_from_rows, grammar_rows, with_seed
from plantL.presets import PRESETS
from plantL.shapes import garden_layout


class RewriteTests(unittest.TestCase):
    def test_deterministic_rewrite_applies_rules(self):
        grammar = Grammar("X", {"X": [(1.0, "F[+X]-X")]})
        self.assertEqual(rewrite(grammar, 2, seed=1), "F[+F[+X]-X]-F[+X]-X")

    def test_same_seed_gives_same_commands(self):
        grammar = PRESETS["WILDFLOWER"].grammar
        self.assertEqual(rewrite(grammar, 5, seed=42), rewrite(grammar, 5, seed=42))

    def test_different_seeds_give_different_commands(self):
        grammar = PRESETS["WILDFLOWER"].grammar
        variants = {rewrite(grammar, 5, seed=seed) for seed in range(10)}
        self.assertGreater(len(variants), 5)

    def test_zero_variation_always_picks_first_production(self):
        grammar = PRESETS["FLOWERING_BUSH"].grammar
        variants = {rewrite(grammar, 4, seed=seed, variation=0.0) for seed in range(10)}
        self.assertEqual(len(variants), 1)

    def test_weights_are_respected(self):
        grammar = Grammar("A", {"A": [(0.8, "x"), (0.2, "y")]})
        picks = [rewrite(grammar, 1, seed=seed, variation=1.0) for seed in range(2000)]
        share = picks.count("x") / len(picks)
        self.assertAlmostEqual(share, 0.8, delta=0.05)

    def test_terminal_rules_replace_remaining_symbols(self):
        grammar = Grammar("A", {"A": [(1.0, "FA")]}, terminal={"A": "K"})
        self.assertEqual(rewrite(grammar, 2, seed=0), "FFK")

    def test_size_limit_raises(self):
        grammar = Grammar("F", {"F": [(1.0, "FF")]})
        with self.assertRaises(GrammarTooLarge):
            rewrite(grammar, 20, seed=0, max_symbols=10_000)

    def test_unbalanced_grammar_is_rejected(self):
        grammar = Grammar("F", {"F": [(1.0, "F[+F")]})
        with self.assertRaises(GrammarError):
            rewrite(grammar, 1, seed=0)

    def test_presets_are_balanced_after_rewrite(self):
        for key, preset in PRESETS.items():
            with self.subTest(preset=key):
                commands = rewrite(preset.grammar, preset.iterations, seed=7)
                self.assertTrue(is_balanced(commands))


class TurtleTests(unittest.TestCase):
    def test_straight_line_goes_up(self):
        settings = TurtleSettings(segment_length=1.0, variation=0.0, tropism=0.0)
        plant = interpret("FFF", settings, seed=0)
        self.assertEqual(len(plant.branches), 1)
        x, y, z, _ = plant.branches[0][-1]
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, 3.0)

    def test_branch_returns_to_junction(self):
        settings = TurtleSettings(segment_length=1.0, angle=90.0, variation=0.0, length_decay=1.0)
        plant = interpret("F[+F]F", settings, seed=0)
        self.assertEqual(len(plant.branches), 2)
        side, trunk = plant.branches
        self.assertAlmostEqual(side[0][2], 1.0)
        self.assertAlmostEqual(abs(side[-1][0]) + abs(side[-1][1]), 1.0)
        self.assertAlmostEqual(trunk[-1][2], 2.0)

    def test_width_tapers_into_branches(self):
        settings = TurtleSettings(variation=0.0, base_width=0.1, branch_width_ratio=0.5, segment_taper=1.0)
        plant = interpret("F[F]", settings, seed=0)
        side = plant.branches[0]
        self.assertAlmostEqual(side[0][3], 0.05)

    def test_leaf_and_flower_markers(self):
        settings = TurtleSettings(variation=0.0)
        plant = interpret("F[&L]FK", settings, seed=0)
        self.assertEqual(len(plant.leaves), 1)
        self.assertEqual(len(plant.flowers), 1)

    def test_unmatched_bracket_raises(self):
        with self.assertRaises(GrammarError):
            interpret("F]", TurtleSettings(), seed=0)
        with self.assertRaises(GrammarError):
            interpret("F[F", TurtleSettings(), seed=0)

    def test_frame_stays_orthonormal(self):
        settings = TurtleSettings(tropism=0.1, variation=1.0)
        plant = interpret("F+F&F/F^F-F\\F" * 20 + "K", settings, seed=3)
        frame = plant.flowers[0].frame
        for vector in (frame.heading, frame.left, frame.up):
            self.assertAlmostEqual(math.sqrt(sum(c * c for c in vector)), 1.0, places=6)


class PresetTests(unittest.TestCase):
    def test_every_preset_generates_finite_geometry(self):
        for key in PRESETS:
            with self.subTest(preset=key):
                plant, leaves, flowers = build_plant(default_request(key, seed=3))
                self.assertGreater(plant.segment_count(), 10)
                self.assertGreater(len(leaves.faces), 0)
                for vertex in leaves.vertices + flowers.vertices:
                    self.assertTrue(all(math.isfinite(c) for c in vertex))
                for branch in plant.branches:
                    for point in branch:
                        self.assertTrue(all(math.isfinite(c) for c in point))

    def test_flowering_presets_have_flowers(self):
        for key in ("WILDFLOWER", "FLOWERING_BUSH"):
            with self.subTest(preset=key):
                plant, _, flowers = build_plant(default_request(key, seed=3))
                self.assertGreater(len(plant.flowers), 0)
                self.assertGreater(len(flowers.faces), 0)

    def test_face_indices_are_valid(self):
        _, leaves, flowers = build_plant(default_request("WILDFLOWER", seed=9))
        for builder in (leaves, flowers):
            count = len(builder.vertices)
            self.assertEqual(len(builder.colors), count)
            for face in builder.faces:
                self.assertGreaterEqual(len(face), 3)
                self.assertTrue(all(0 <= index < count for index in face))
                self.assertEqual(len(set(face)), len(face))

    def test_seeds_change_the_shape(self):
        request = default_request("SMALL_TREE")
        first, _, _ = build_plant(with_seed(request, 1))
        second, _, _ = build_plant(with_seed(request, 2))
        self.assertNotEqual(first.bounds(), second.bounds())

    def test_same_request_is_reproducible(self):
        request = default_request("FERN", seed=5)
        first, _, _ = build_plant(request)
        second, _, _ = build_plant(request)
        self.assertEqual(first.branches, second.branches)

    def test_generate_matches_pipeline(self):
        request = default_request("WILDFLOWER", seed=4)
        plant = generate(PRESETS["WILDFLOWER"].grammar, request.iterations, request.settings, 4)
        pipeline_plant, _, _ = build_plant(request)
        self.assertEqual(plant.commands, pipeline_plant.commands)


class EditableGrammarTests(unittest.TestCase):
    def test_preset_round_trips_through_rows(self):
        for key, preset in PRESETS.items():
            with self.subTest(preset=key):
                rebuilt = grammar_from_rows(preset.grammar.axiom, grammar_rows(preset.grammar))
                self.assertEqual(rebuilt, preset.grammar)

    def test_rows_build_rules_and_final_rules(self):
        grammar = grammar_from_rows(
            "A",
            [
                GrammarRow("A", "F[+A]A", 2.0),
                GrammarRow("A", "FA", 1.0),
                GrammarRow("A", "K", terminal=True),
            ],
        )
        self.assertEqual(grammar.rules, {"A": [(2.0, "F[+A]A"), (1.0, "FA")]})
        self.assertEqual(grammar.terminal, {"A": "K"})

    def test_whitespace_is_ignored(self):
        grammar = grammar_from_rows(" F A ", [GrammarRow(" A ", "F [ +A ] A")])
        self.assertEqual(grammar.axiom, "FA")
        self.assertEqual(grammar.rules["A"], [(1.0, "F[+A]A")])

    def test_disabled_rows_are_skipped(self):
        grammar = grammar_from_rows("A", [GrammarRow("A", "FA"), GrammarRow("A", "XX", enabled=False)])
        self.assertEqual(grammar.rules["A"], [(1.0, "FA")])

    def test_invalid_rows_name_the_rule(self):
        cases = [
            ([GrammarRow("AB", "F")], "Rule 1"),
            ([GrammarRow("A", "F"), GrammarRow("A", "F[+A")], "Rule 2"),
            ([GrammarRow("A", "F", weight=0.0)], "Rule 1"),
            ([GrammarRow("[", "F")], "Rule 1"),
            ([GrammarRow("A", "K", terminal=True), GrammarRow("A", "L", terminal=True)], "Rule 2"),
        ]
        for rows, expected in cases:
            with self.subTest(rows=rows):
                with self.assertRaisesRegex(GrammarError, expected):
                    grammar_from_rows("A", rows)

    def test_unbalanced_axiom_is_rejected(self):
        with self.assertRaisesRegex(GrammarError, "Axiom"):
            grammar_from_rows("[A", [GrammarRow("A", "F")])

    def test_custom_grammar_drives_the_plant(self):
        request = default_request("WILDFLOWER", seed=2)
        custom = grammar_from_rows("FFFK", [])
        plant, _, flowers = build_plant(replace(request, grammar=custom))
        self.assertEqual(plant.commands, "FFFK")
        self.assertEqual(len(plant.branches), 1)
        self.assertEqual(len(plant.flowers), 1)
        self.assertGreater(len(flowers.faces), 0)


class LayoutTests(unittest.TestCase):
    def test_single_plant_at_origin(self):
        self.assertEqual(garden_layout(1, 5.0, 0), [(0.0, 0.0, 0.0)])

    def test_layout_count_and_bounds(self):
        positions = garden_layout(9, 3.0, 2)
        self.assertEqual(len(positions), 9)
        for x, y, _ in positions:
            self.assertLessEqual(abs(x), 2.0)
            self.assertLessEqual(abs(y), 2.0)


if __name__ == "__main__":
    unittest.main()
