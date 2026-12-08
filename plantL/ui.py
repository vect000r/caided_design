import random
from contextlib import contextmanager

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

from . import geometry
from .generator import GrammarError, TurtleSettings
from .pipeline import GrammarRow, PlantRequest, compact, grammar_from_rows, grammar_rows
from .presets import PALETTES, PRESETS, WILDFLOWER

SYMBOL_REFERENCE = (
    ("F", "segment forward"),
    ("+ -", "yaw by branch angle"),
    ("& ^", "pitch by branch angle"),
    ("/ \\", "roll by divergence angle"),
    ("|", "turn around"),
    ("!", "thinner stem"),
    ("[ ]", "start / end branch"),
    ("L", "leaf"),
    ("K", "flower"),
    ("other", "growth point, only rewritten"),
)

PRESET_FIELDS = (
    "iterations",
    "angle",
    "roll_angle",
    "segment_length",
    "length_decay",
    "base_width",
    "branch_width_ratio",
    "segment_taper",
    "tropism",
    "wiggle",
    "leaf_size",
    "leaf_aspect",
    "leaf_width_scaling",
    "flower_size",
    "petal_count",
)

loading_preset = False


@contextmanager
def batch_edit():
    global loading_preset
    previous = loading_preset
    loading_preset = True
    try:
        yield
    finally:
        loading_preset = previous


def regenerate(settings, context):
    if loading_preset or not settings.auto_update:
        return
    run_generation(context.scene, settings)


def regenerate_scene(_, context):
    regenerate(context.scene.plantl, context)


def load_parameters(settings):
    preset = PRESETS[settings.preset]
    with batch_edit():
        for name in PRESET_FIELDS:
            setattr(settings, name, getattr(preset, name))


def load_grammar(settings):
    grammar = PRESETS[settings.preset].grammar
    with batch_edit():
        settings.rules.clear()
        for row in grammar_rows(grammar):
            rule = settings.rules.add()
            rule.symbol = row.symbol
            rule.successor = row.successor
            rule.weight = row.weight
            rule.terminal = row.terminal
            rule.enabled = row.enabled
        settings.axiom = grammar.axiom
        settings.active_rule = 0
        settings.grammar_loaded = True


def ensure_grammar(settings):
    if not settings.grammar_loaded:
        load_grammar(settings)


def apply_preset(settings, context):
    load_parameters(settings)
    load_grammar(settings)
    regenerate(settings, context)


def edited_rows(settings):
    return [GrammarRow(r.symbol, r.successor, r.weight, r.terminal, r.enabled) for r in settings.rules]


def current_grammar(settings):
    if not settings.grammar_loaded:
        return PRESETS[settings.preset].grammar
    return grammar_from_rows(settings.axiom, edited_rows(settings))


def grammar_is_modified(settings):
    if not settings.grammar_loaded:
        return False
    preset = PRESETS[settings.preset].grammar
    normalized = [
        (compact(r.symbol), compact(r.successor), round(r.weight, 4), r.terminal, r.enabled)
        for r in edited_rows(settings)
    ]
    original = [(r.symbol, r.successor, round(r.weight, 4), r.terminal, r.enabled) for r in grammar_rows(preset)]
    return compact(settings.axiom) != preset.axiom or normalized != original


def request_from(settings, grammar):
    turtle = TurtleSettings(
        angle=settings.angle,
        roll_angle=settings.roll_angle,
        segment_length=settings.segment_length,
        length_decay=settings.length_decay,
        base_width=settings.base_width,
        branch_width_ratio=settings.branch_width_ratio,
        segment_taper=settings.segment_taper,
        tropism=settings.tropism,
        wiggle=settings.wiggle,
        leaf_size=settings.leaf_size,
        leaf_width_scaling=settings.leaf_width_scaling,
        flower_size=settings.flower_size,
        petal_count=settings.petal_count,
        variation=settings.variation,
    )
    return PlantRequest(
        preset=settings.preset,
        seed=settings.seed,
        iterations=settings.iterations,
        variation=settings.variation,
        settings=turtle,
        leaf_aspect=settings.leaf_aspect,
        palette=settings.palette,
        grammar=grammar,
    )


def run_generation(scene, settings):
    try:
        request = request_from(settings, current_grammar(settings))
        _, statistics = geometry.generate_garden(scene, request, settings.count, settings.area)
    except GrammarError as error:
        settings.status = f"Error: {error}"
        settings.symbol_count = 0
        return False, str(error)
    settings.symbol_count = statistics["symbols"]
    settings.status = (
        f"{settings.count} plant(s): {statistics['segments']} segments, "
        f"{statistics['leaves']} leaves, {statistics['flowers']} flowers"
    )
    return True, settings.status


def float_prop(name, default, minimum, maximum, **extra):
    return FloatProperty(name=name, default=default, min=minimum, max=maximum, update=regenerate, **extra)


class PlantLRule(bpy.types.PropertyGroup):
    enabled: BoolProperty(name="Enabled", description="Use this rule", default=True, update=regenerate_scene)
    symbol: StringProperty(
        name="Symbol",
        description="Predecessor: the single symbol this rule rewrites",
        default="A",
        update=regenerate_scene,
    )
    successor: StringProperty(
        name="Successor",
        description="Symbols that replace the predecessor",
        default="F",
        update=regenerate_scene,
    )
    weight: FloatProperty(
        name="Weight",
        description="Relative probability among rules of the same symbol. At Variation 0 the first rule always wins",
        default=1.0,
        min=0.0,
        soft_max=10.0,
        update=regenerate_scene,
    )
    terminal: BoolProperty(
        name="Final",
        description="Apply once after the last iteration to turn remaining growth points into leaves or flowers",
        default=False,
        update=regenerate_scene,
    )


class PlantLSettings(bpy.types.PropertyGroup):
    preset: EnumProperty(
        name="Plant",
        items=[(key, preset.label, preset.description) for key, preset in PRESETS.items()],
        default=WILDFLOWER.key,
        update=apply_preset,
    )
    seed: IntProperty(name="Seed", default=1, min=0, update=regenerate)
    variation: float_prop("Variation", 0.6, 0.0, 1.0, subtype="FACTOR")
    iterations: IntProperty(name="Iterations", default=WILDFLOWER.iterations, min=1, max=14, update=regenerate)
    angle: float_prop("Branch angle", WILDFLOWER.angle, 0.0, 120.0)
    roll_angle: float_prop("Divergence angle", WILDFLOWER.roll_angle, 0.0, 360.0)
    segment_length: float_prop("Segment length", WILDFLOWER.segment_length, 0.001, 2.0, unit="LENGTH")
    length_decay: float_prop("Length decay", WILDFLOWER.length_decay, 0.3, 1.2)
    base_width: float_prop("Base width", WILDFLOWER.base_width, 0.0005, 0.5, unit="LENGTH", precision=4)
    branch_width_ratio: float_prop("Branch width ratio", WILDFLOWER.branch_width_ratio, 0.1, 1.0)
    segment_taper: float_prop("Segment taper", WILDFLOWER.segment_taper, 0.5, 1.0)
    tropism: float_prop("Tropism", WILDFLOWER.tropism, -0.3, 0.3)
    wiggle: float_prop("Wiggle", WILDFLOWER.wiggle, 0.0, 30.0)
    leaf_size: float_prop("Leaf size", WILDFLOWER.leaf_size, 0.0, 1.0, unit="LENGTH")
    leaf_aspect: float_prop("Leaf width", WILDFLOWER.leaf_aspect, 0.05, 1.5)
    leaf_width_scaling: float_prop("Leaf size by stem width", WILDFLOWER.leaf_width_scaling, 0.0, 2.0)
    flower_size: float_prop("Flower size", WILDFLOWER.flower_size, 0.0, 0.5, unit="LENGTH")
    petal_count: IntProperty(name="Petals", default=WILDFLOWER.petal_count, min=3, max=24, update=regenerate)
    palette: EnumProperty(
        name="Palette",
        items=[(key, label, "") for key, (label, _) in PALETTES.items()],
        default="MEADOW",
        update=regenerate,
    )
    count: IntProperty(name="Count", default=1, min=1, max=100, update=regenerate)
    area: float_prop("Area", 3.0, 0.1, 50.0, unit="LENGTH")
    auto_update: BoolProperty(name="Live update", default=True)
    axiom: StringProperty(name="Axiom", description="Start string of the L-system", update=regenerate)
    rules: CollectionProperty(type=PlantLRule)
    active_rule: IntProperty(name="Active rule", default=0)
    grammar_loaded: BoolProperty(default=False)
    show_reference: BoolProperty(name="Symbol reference", default=False)
    symbol_count: IntProperty(name="Symbols", default=0)
    status: StringProperty(name="Status", default="")


class PLANTL_OT_generate(bpy.types.Operator):
    bl_idname = "plantl.generate"
    bl_label = "Generate"
    bl_description = "Generate plants from the stochastic L-system, replacing previous PlantL output"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        ok, message = run_generation(context.scene, context.scene.plantl)
        self.report({"INFO"} if ok else {"ERROR"}, message)
        return {"FINISHED"} if ok else {"CANCELLED"}


class PLANTL_OT_new_seed(bpy.types.Operator):
    bl_idname = "plantl.new_seed"
    bl_label = "New Seed"
    bl_description = "Pick a random seed and regenerate"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.plantl
        settings.seed = random.randint(0, 99_999)
        if not settings.auto_update:
            run_generation(context.scene, settings)
        return {"FINISHED"}


class PLANTL_OT_reset_preset(bpy.types.Operator):
    bl_idname = "plantl.reset_preset"
    bl_label = "Reset Parameters"
    bl_description = "Restore the selected plant's default parameters"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.plantl
        load_parameters(settings)
        regenerate(settings, context)
        return {"FINISHED"}


class PLANTL_OT_clear(bpy.types.Operator):
    bl_idname = "plantl.clear"
    bl_label = "Clear"
    bl_description = "Remove all objects generated by PlantL"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        geometry.clear_generated()
        context.scene.plantl.status = ""
        return {"FINISHED"}


class PlantLPanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "PlantL"


class PLANTL_PT_main(PlantLPanel, bpy.types.Panel):
    bl_idname = "PLANTL_PT_main"
    bl_label = "PlantL"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.plantl
        layout.prop(settings, "preset")
        row = layout.row(align=True)
        row.prop(settings, "seed")
        row.operator("plantl.new_seed", text="", icon="FILE_REFRESH")
        layout.prop(settings, "variation", slider=True)
        layout.prop(settings, "palette")
        row = layout.row(align=True)
        row.prop(settings, "count")
        row.prop(settings, "area")
        row = layout.row(align=True)
        row.scale_y = 1.4
        row.operator("plantl.generate", icon="OUTLINER_OB_CURVES")
        row.operator("plantl.clear", text="", icon="TRASH")
        layout.prop(settings, "auto_update")
        if settings.status:
            layout.label(text=settings.status, icon="ERROR" if settings.status.startswith("Error") else "INFO")


class PLANTL_PT_growth(PlantLPanel, bpy.types.Panel):
    bl_idname = "PLANTL_PT_growth"
    bl_label = "Growth"
    bl_parent_id = "PLANTL_PT_main"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        settings = context.scene.plantl
        for name in ("iterations", "angle", "roll_angle", "segment_length", "length_decay", "tropism", "wiggle"):
            layout.prop(settings, name)
        layout.operator("plantl.reset_preset", icon="LOOP_BACK")


class PLANTL_PT_shape(PlantLPanel, bpy.types.Panel):
    bl_idname = "PLANTL_PT_shape"
    bl_label = "Stems, Leaves and Flowers"
    bl_parent_id = "PLANTL_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        settings = context.scene.plantl
        for name in (
            "base_width",
            "branch_width_ratio",
            "segment_taper",
            "leaf_size",
            "leaf_aspect",
            "leaf_width_scaling",
            "flower_size",
            "petal_count",
        ):
            layout.prop(settings, name)


class GrammarOperator:
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.plantl
        ensure_grammar(settings)
        self.edit(settings)
        regenerate(settings, context)
        return {"FINISHED"}


class PLANTL_OT_rule_add(GrammarOperator, bpy.types.Operator):
    bl_idname = "plantl.rule_add"
    bl_label = "Add Rule"
    bl_description = "Add a production below the selected one"

    def edit(self, settings):
        index = min(settings.active_rule, len(settings.rules) - 1)
        symbol = settings.rules[index].symbol if index >= 0 else "A"
        with batch_edit():
            rule = settings.rules.add()
            rule.symbol = symbol
            rule.successor = "F" + symbol
            rule.weight = 1.0
        target = index + 1
        settings.rules.move(len(settings.rules) - 1, target)
        settings.active_rule = target


class PLANTL_OT_rule_remove(GrammarOperator, bpy.types.Operator):
    bl_idname = "plantl.rule_remove"
    bl_label = "Remove Rule"
    bl_description = "Remove the selected production"

    @classmethod
    def poll(cls, context):
        return len(context.scene.plantl.rules) > 0

    def edit(self, settings):
        index = settings.active_rule
        if 0 <= index < len(settings.rules):
            settings.rules.remove(index)
            settings.active_rule = max(0, min(index, len(settings.rules) - 1))


class PLANTL_OT_rule_move(GrammarOperator, bpy.types.Operator):
    bl_idname = "plantl.rule_move"
    bl_label = "Move Rule"
    bl_description = "Move the selected production; the first rule of a symbol is its canonical rule"

    direction: EnumProperty(items=[("UP", "Up", ""), ("DOWN", "Down", "")])

    def edit(self, settings):
        index = settings.active_rule
        target = index - 1 if self.direction == "UP" else index + 1
        if 0 <= index < len(settings.rules) and 0 <= target < len(settings.rules):
            settings.rules.move(index, target)
            settings.active_rule = target


class PLANTL_OT_reset_grammar(GrammarOperator, bpy.types.Operator):
    bl_idname = "plantl.reset_grammar"
    bl_label = "Reset Grammar"
    bl_description = "Load the axiom and productions of the selected plant preset"

    def edit(self, settings):
        load_grammar(settings)


class PLANTL_UL_rules(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "enabled", text="")
        body = row.row(align=True)
        body.active = item.enabled
        symbol = body.row(align=True)
        symbol.ui_units_x = 1.4
        symbol.prop(item, "symbol", text="")
        arrow = body.row(align=True)
        arrow.ui_units_x = 1.0
        arrow.label(text="⇒" if item.terminal else "→")
        body.prop(item, "successor", text="")
        weight = body.row(align=True)
        weight.ui_units_x = 2.6
        if item.terminal:
            weight.label(text="final")
        else:
            weight.prop(item, "weight", text="")


class PLANTL_PT_grammar(PlantLPanel, bpy.types.Panel):
    bl_idname = "PLANTL_PT_grammar"
    bl_label = "Grammar"
    bl_parent_id = "PLANTL_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        settings = context.scene.plantl
        if not settings.grammar_loaded:
            layout.label(text=f"Using the {PRESETS[settings.preset].label} grammar", icon="INFO")
            layout.operator("plantl.reset_grammar", text="Edit Grammar", icon="GREASEPENCIL")
            return
        layout.prop(settings, "axiom")
        row = layout.row()
        row.template_list("PLANTL_UL_rules", "", settings, "rules", settings, "active_rule", rows=6)
        buttons = row.column(align=True)
        buttons.operator("plantl.rule_add", text="", icon="ADD")
        buttons.operator("plantl.rule_remove", text="", icon="REMOVE")
        buttons.separator()
        buttons.operator("plantl.rule_move", text="", icon="TRIA_UP").direction = "UP"
        buttons.operator("plantl.rule_move", text="", icon="TRIA_DOWN").direction = "DOWN"
        if 0 <= settings.active_rule < len(settings.rules):
            rule = settings.rules[settings.active_rule]
            box = layout.box()
            box.use_property_split = True
            box.prop(rule, "symbol")
            box.prop(rule, "successor")
            box.prop(rule, "terminal")
            weight = box.row()
            weight.active = not rule.terminal
            weight.prop(rule, "weight")
        footer = layout.row()
        if grammar_is_modified(settings):
            footer.label(text="Custom grammar", icon="MODIFIER")
        else:
            footer.label(text=f"{PRESETS[settings.preset].label} preset", icon="CHECKMARK")
        footer.operator("plantl.reset_grammar", text="Reset", icon="LOOP_BACK")
        if settings.status.startswith("Error"):
            layout.label(text=settings.status[len("Error: ") :], icon="ERROR")
        elif settings.symbol_count:
            layout.label(text=f"Expanded string: {settings.symbol_count:,} symbols", icon="SORTALPHA")
        reference = layout.column(align=True)
        reference.prop(
            settings,
            "show_reference",
            icon="DISCLOSURE_TRI_DOWN" if settings.show_reference else "DISCLOSURE_TRI_RIGHT",
            emboss=False,
        )
        if settings.show_reference:
            for symbols, meaning in SYMBOL_REFERENCE:
                line = reference.split(factor=0.25)
                line.label(text=symbols)
                line.label(text=meaning)


CLASSES = (
    PlantLRule,
    PlantLSettings,
    PLANTL_OT_generate,
    PLANTL_OT_new_seed,
    PLANTL_OT_reset_preset,
    PLANTL_OT_clear,
    PLANTL_OT_rule_add,
    PLANTL_OT_rule_remove,
    PLANTL_OT_rule_move,
    PLANTL_OT_reset_grammar,
    PLANTL_UL_rules,
    PLANTL_PT_main,
    PLANTL_PT_growth,
    PLANTL_PT_shape,
    PLANTL_PT_grammar,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.plantl = PointerProperty(type=PlantLSettings)


def unregister():
    del bpy.types.Scene.plantl
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
