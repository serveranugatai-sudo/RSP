"""Times of day for the Blender scene: sky, sun, haze and how much the lamps show."""
import math

import bpy
from mathutils import Vector

# Where the sun stands: direction on the ground, then height, in degrees. The satellite map
# puts east at -16 (towards the club house), south at -106 and west at 164, so Block F's long front
# faces south. Day is an early winter afternoon in Ranchi and sunset the last hour of sun.
LOOKS = {
    "day": {
        "sky": [(0.0, (0.50, 0.60, 0.72)), (0.04, (0.62, 0.74, 0.88)), (0.15, (0.34, 0.54, 0.86)), (0.45, (0.12, 0.30, 0.70)), (1.0, (0.05, 0.16, 0.50))],
        "sky_strength": 1.0, "cloud": (0.95, 0.97, 1.0), "cloud_amount": 0.75,
        "glow": (1.0, 0.92, 0.78), "glow_strength": 0.25,
        "sun": (-119, 42), "sun_energy": 6.5, "sun_color": (1, 0.88, 0.70), "sun_size": 0.6,
        "haze": (0.50, 0.62, 0.78), "haze_limit": 0.65, "lamps": 0.0, "rooms": 0.03, "exposure": -0.2,
    },
    "sunset": {
        "sky": [(0.0, (0.42, 0.27, 0.22)), (0.03, (0.95, 0.50, 0.25)), (0.10, (0.60, 0.40, 0.38)), (0.24, (0.24, 0.30, 0.52)), (1.0, (0.07, 0.14, 0.40))],
        "sky_strength": 0.62, "cloud": (1.0, 0.42, 0.24), "cloud_amount": 0.8,
        "glow": (1.0, 0.45, 0.12), "glow_strength": 1.1,
        "sun": (-157, 14), "sun_energy": 7.5, "sun_color": (1, 0.62, 0.34), "sun_size": 1.0,
        "haze": (0.40, 0.28, 0.27), "haze_limit": 0.6, "lamps": 0.45, "rooms": 1.0, "exposure": 0.3,
    },
    "evening": None,  # The scene as it was first built.
    "night": {
        "sky": [(0.0, (0.022, 0.026, 0.045)), (0.03, (0.040, 0.036, 0.052)), (0.12, (0.012, 0.018, 0.042)), (0.35, (0.004, 0.008, 0.024)), (1.0, (0.001, 0.003, 0.011))],
        "sky_strength": 1.0, "cloud": (0.030, 0.034, 0.060), "cloud_amount": 0.5,
        "glow": (0, 0, 0), "glow_strength": 0.0,
        "sun": (-60, 48), "sun_energy": 0.55, "sun_color": (0.55, 0.68, 1.0), "sun_size": 1.5,
        "haze": (0.016, 0.022, 0.046), "haze_limit": 0.85, "lamps": 0.8, "rooms": 1.0, "exposure": 1.3,
    },
}

# How brightly rooms glow in the version of each view that has every room lit.
CHOSEN_GLOW = {"day": 5.0, "sunset": 2.4, "evening": 1.5, "night": 1.5}


def indoor_strength(look):
    """Lights under Block F stay on all day; a camera set for daylight still needs them a little stronger."""
    return 2 ** ((1.3 - look["exposure"]) * 0.7)


def direction(angle, height):
    a, h = math.radians(angle), math.radians(height)
    return Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h)))


def paint_sky(world, look, toward):
    """Colours a world; `toward` is where a bright patch round the sun belongs, if anywhere."""
    tree = world.node_tree
    nodes, link = tree.nodes, tree.links.new
    kinds = {}
    for node in nodes:
        kinds.setdefault(node.type, []).append(node)
    ramp = next(n for n in kinds["VALTORGB"] if len(n.color_ramp.elements) == 5)
    thin = next(n for n in kinds["VALTORGB"] if n is not ramp)
    for element, (position, color) in zip(ramp.color_ramp.elements, look["sky"]):
        element.position = position
        element.color = (*color, 1)
    thin.color_ramp.elements[1].color = (*(look["cloud_amount"],) * 3, 1)
    mix = next(n for n in kinds["MIX"] if n.blend_type == "MIX")
    mix.inputs[7].default_value = (*look["cloud"], 1)
    background = kinds["BACKGROUND"][0]
    background.inputs["Strength"].default_value = look["sky_strength"]
    if not look["glow_strength"] or toward is None:
        return
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = toward
    link(kinds["TEX_COORD"][0].outputs["Generated"], dot.inputs[0])
    power = nodes.new("ShaderNodeMath")
    power.operation = "POWER"
    power.use_clamp = True
    power.inputs[1].default_value = 7
    link(dot.outputs["Value"], power.inputs[0])
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = look["glow_strength"]
    link(power.outputs[0], scale.inputs[0])
    glow = nodes.new("ShaderNodeMix")
    glow.data_type = "RGBA"
    glow.blend_type = "ADD"
    glow.clamp_factor = False
    link(scale.outputs[0], glow.inputs[0])
    link(mix.outputs[2], glow.inputs[6])
    glow.inputs[7].default_value = (*look["glow"], 1)
    link(glow.outputs[2], background.inputs["Color"])


def aim_sun(name, sun):
    """Points the sun lamp and returns the direction towards the sun."""
    azimuth, height = (math.radians(a) for a in LOOKS[name]["sun"])
    toward = Vector((math.cos(azimuth) * math.cos(height), math.sin(azimuth) * math.cos(height), math.sin(height)))
    sun.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    return toward


def apply(name, scene, sun):
    """Returns whether the sun is fixed in place rather than following the camera."""
    look = LOOKS[name]
    if look is None:
        return False
    tree = scene.world.node_tree
    nodes, link = tree.nodes, tree.links.new
    kinds = {}
    for node in nodes:
        kinds.setdefault(node.type, []).append(node)
    ramp = next(n for n in kinds["VALTORGB"] if len(n.color_ramp.elements) == 5)
    thin = next(n for n in kinds["VALTORGB"] if n is not ramp)
    for element, (position, color) in zip(ramp.color_ramp.elements, look["sky"]):
        element.position = position
        element.color = (*color, 1)
    thin.color_ramp.elements[1].color = (*(look["cloud_amount"],) * 3, 1)
    mix = kinds["MIX"][0]
    mix.inputs[7].default_value = (*look["cloud"], 1)
    background = kinds["BACKGROUND"][0]
    background.inputs["Strength"].default_value = look["sky_strength"]

    toward = aim_sun(name, sun)
    if look["glow_strength"]:
        # A bright patch of sky around the sun.
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = toward
        link(kinds["TEX_COORD"][0].outputs["Generated"], dot.inputs[0])
        power = nodes.new("ShaderNodeMath")
        power.operation = "POWER"
        power.use_clamp = True
        power.inputs[1].default_value = 7
        link(dot.outputs["Value"], power.inputs[0])
        glow = nodes.new("ShaderNodeMix")
        glow.data_type = "RGBA"
        glow.blend_type = "ADD"
        glow.clamp_factor = False
        scale = nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = look["glow_strength"]
        link(power.outputs[0], scale.inputs[0])
        link(scale.outputs[0], glow.inputs[0])
        link(mix.outputs[2], glow.inputs[6])
        glow.inputs[7].default_value = (*look["glow"], 1)
        link(glow.outputs[2], background.inputs["Color"])

    sun.data.energy = look["sun_energy"]
    sun.data.color = look["sun_color"]
    sun.data.angle = math.radians(look["sun_size"])

    for light in bpy.data.lights:
        if light is not sun.data:
            light.energy *= indoor_strength(look) if light.get("indoors") else look["lamps"]
    for material in bpy.data.materials:
        if not material.node_tree:
            continue
        for node in material.node_tree.nodes:
            if node.type == "EMISSION":  # Only the haze uses these.
                node.inputs["Color"].default_value = (*look["haze"], 1)
            elif node.type == "MAP_RANGE":
                node.inputs["To Max"].default_value = look["haze_limit"]
                # Start further off, so the other blocks stay crisp from the air.
                node.inputs["From Min"].default_value = max(node.inputs["From Min"].default_value, 300)
                node.inputs["From Max"].default_value = 1500
            elif node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value:
                if material.name.startswith("indoor"):
                    node.inputs["Emission Strength"].default_value *= min(2, indoor_strength(look))
                    continue
                room = "window" in material.name or "house light" in material.name
                node.inputs["Emission Strength"].default_value *= look["rooms"] if room else max(look["lamps"], 0.02)
        if material.name.startswith("land"):  # Scrub and dry earth, once there is light to see it by.
            ground = next(n for n in material.node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
            ground[0].color = (0.045, 0.075, 0.02, 1)
            ground[1].color = (0.19, 0.155, 0.085, 1)
    scene.view_settings.exposure = look["exposure"]
    return True
