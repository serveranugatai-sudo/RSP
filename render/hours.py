"""One render for the whole day.

Every view is rendered twice: once with seven suns along Ranchi's winter path and the sky, each
light in a layer of its own, and once with only the lamps, rooms and moon. Any hour is then a mix
of those layers, so ten times of day cost little more than one. See HOURS for the mixes.
"""
import json
import math
import os

import bpy
import OpenImageIO as oiio

import looks

LATITUDE, TILT = math.radians(23.34), math.radians(-23.4)  # Ranchi, around the winter solstice.
SUN, MOON = 5.0, 0.55


def sun_at(turn):
    """Map angle and height, in degrees, `turn` degrees of the earth after solar noon."""
    h = math.radians(turn)
    up = math.sin(LATITUDE) * math.sin(TILT) + math.cos(LATITUDE) * math.cos(TILT) * math.cos(h)
    east = -math.cos(TILT) * math.sin(h)
    north = math.cos(LATITUDE) * math.sin(TILT) - math.sin(LATITUDE) * math.cos(TILT) * math.cos(h)
    return 74 - math.degrees(math.atan2(east, north)), math.degrees(math.asin(up))


SUNS = {"sun1": -73, "sun2": -55, "sun3": -26, "sun4": 8, "sun5": 36, "sun6": 57, "sun7": 72}

_day, _sunset, _night = looks.LOOKS["day"], looks.LOOKS["sunset"], looks.LOOKS["night"]


def _between(a, b, t):
    """A look part of the way from one to another."""
    def blend(x, y):
        if isinstance(x, (list, tuple)):
            return type(x)(blend(p, q) for p, q in zip(x, y))
        return x + (y - x) * t
    return {key: blend(a[key], b[key]) for key in a}


_dusk = {
    **_night, "sky": [(0.0, (0.11, 0.09, 0.12)), (0.035, (0.36, 0.20, 0.17)), (0.12, (0.15, 0.16, 0.30)), (0.32, (0.040, 0.078, 0.215)), (1.0, (0.012, 0.026, 0.095))],
    "sky_strength": 0.9, "cloud": (0.30, 0.17, 0.20), "cloud_amount": 0.55, "glow": (0.9, 0.30, 0.10), "glow_strength": 0.4,
    "haze": (0.085, 0.080, 0.125), "haze_limit": 0.7, "lamps": 0.55, "rooms": 1.0, "exposure": 1.0,
}
_dawn = {
    **_dusk, "sky": [(0.0, (0.10, 0.10, 0.14)), (0.035, (0.34, 0.22, 0.22)), (0.12, (0.17, 0.19, 0.33)), (0.32, (0.050, 0.095, 0.245)), (1.0, (0.014, 0.032, 0.11))],
    "cloud": (0.32, 0.20, 0.24), "glow": (0.9, 0.40, 0.22), "lamps": 0.4, "rooms": 0.6,
}
_sunrise = {**_sunset, "glow": (1.0, 0.55, 0.25), "cloud": (1.0, 0.55, 0.40), "lamps": 0.06, "rooms": 0.35, "exposure": 0.35}

# name: sky and mood, which sun, its strength and colour.
HOURS = {
    "night": (_night, None, 0, (1, 1, 1)),
    "dawn": (_dawn, "sun1", 0, (1, 1, 1)),
    "sunrise": (_sunrise, "sun1", 4.6, (1, 0.60, 0.36)),
    "morning": (_between(_sunset, _day, 0.72) | {"lamps": 0.0, "rooms": 0.08, "exposure": 0.0}, "sun2", 6.4, (1, 0.80, 0.58)),
    "forenoon": (_day, "sun3", 6.5, (1, 0.89, 0.73)),
    "noon": (_day, "sun4", 6.5, (1, 0.90, 0.75)),
    "afternoon": (_day, "sun5", 6.5, (1, 0.87, 0.69)),
    "golden": (_between(_sunset, _day, 0.55) | {"lamps": 0.0, "rooms": 0.15, "exposure": 0.05}, "sun6", 7.0, (1, 0.74, 0.47)),
    "sunset": (_sunset | {"lamps": 0.3}, "sun7", 6.0, (1, 0.55, 0.28)),
    "dusk": (_dusk, "sun7", 0, (1, 1, 1)),
}
PARTS = {"day": (*SUNS, "sky"), "night": ("lamps", "rooms", "moon", "indoors"), "glow": ("rooms",)}
OVERLAP = 32  # Pixels each half of an all-round picture reaches past the middle; the same in mix.py.
GROUPS = [*SUNS, "sky", "lamps", "rooms", "moon", "indoors"]


def whole(path):
    """Whether every layer of a file can be read and has light in it. Short of memory, Blender leaves the last ones out, or black, without a word."""
    file, part, dark = oiio.ImageInput.open(path), 0, 0
    if not file:
        return False
    try:
        while file.seek_subimage(part, 0):
            pixels = file.read_image(part, 0, 0, file.spec().nchannels, "half")
            if pixels is None:
                return False
            dark += file.spec().nchannels >= 3 and not pixels[..., :3].any()
            part += 1
        return part > 0 and not dark
    finally:
        file.close()


def table():
    """What mix.py needs to know about every hour."""
    return {name: {"sun": sun, "sun_color": [strength / SUN * c for c in color], **{k: look[k] for k in ("haze", "haze_limit", "lamps", "rooms", "exposure")}, "indoors": looks.indoor_strength(look)}
            for name, (look, sun, strength, color) in HOURS.items()}


class Day:
    """Prepares the scene for layered lights and renders views as layers."""

    def __init__(self, scene, old_sun, samples, glass, set_glass, progress):
        self.scene, self.samples, self.set_glass, self.progress = scene, samples, set_glass, progress
        self.glass = glass  # dark, lit
        self.layer = layer = scene.view_layers[0]
        for name in GROUPS:
            layer.lightgroups.add(name=name)
        old_sun.hide_render = True
        self.night_lights = [o for o in scene.objects if o.type == "LIGHT" and o is not old_sun]
        for obj in self.night_lights:
            obj.lightgroup = "indoors" if obj.data.get("indoors") else "lamps"
        self.suns = [self._sun(name, *sun_at(turn), SUN, (1, 1, 1), 0.7) for name, turn in SUNS.items()]
        self.night_lights.append(self._sun("moon", *_night["sun"], MOON, _night["sun_color"], 1.5))
        scene.world.lightgroup = "sky"
        for obj in scene.objects:
            if obj.type == "MESH":
                for material in obj.data.materials:
                    obj.lightgroup = self._kind(material) or obj.lightgroup
        glass[1].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.5
        for material in bpy.data.materials:
            if not material.node_tree:
                continue
            for node in material.node_tree.nodes:
                if node.type == "MAP_RANGE":
                    node.inputs["To Max"].default_value = 0  # The mix adds the haze instead.
            if material.name.startswith("land"):
                ground = next(n for n in material.node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
                ground[0].color = (0.045, 0.075, 0.02, 1)
                ground[1].color = (0.19, 0.155, 0.085, 1)
        looks.paint_sky(scene.world, _day | {"glow_strength": 0}, None)
        self.background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
        self.brightness = self.background.inputs["Strength"].default_value

        scene.render.film_transparent = True
        scene.render.use_compositing = True
        # Cleaning the layers of an all-round picture needs more than the graphics card's 4 GB.
        scene.render.compositor_device = "CPU" if scene.render.resolution_x > 2000 else "GPU"
        scene.cycles.use_denoising = False
        layer.use_pass_mist = True
        layer.cycles.denoising_store_passes = True
        mist = scene.world.mist_settings
        mist.start, mist.depth, mist.falloff = 300, 1200, "LINEAR"
        self.graphs = {kind: self._graph(kind, groups) for kind, groups in PARTS.items()}

    @staticmethod
    def _kind(material):
        for node in material.node_tree.nodes if material and material.node_tree else ():
            if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Strength"].default_value:
                if material.name.startswith("indoor"):
                    return "indoors"
                return "rooms" if "window" in material.name or "house light" in material.name else "lamps"

    def _sun(self, name, angle, height, energy, color, size):
        data = bpy.data.lights.new(name, "SUN")
        data.energy, data.color, data.angle = energy, color, math.radians(size)
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = (-looks.direction(angle, height)).to_track_quat("-Z", "Y").to_euler()
        obj.lightgroup = name
        self.scene.collection.objects.link(obj)
        return obj

    def _graph(self, kind, groups):
        """Cleans the grain from every layer and writes them all into one file."""
        graph = bpy.data.node_groups.new(kind, "CompositorNodeTree")
        layers = graph.nodes.new("CompositorNodeRLayers")
        layers.scene = self.scene
        file = graph.nodes.new("CompositorNodeOutputFile")
        file.format.media_type = "MULTI_LAYER_IMAGE"
        file.format.exr_codec, file.format.color_depth = "DWAA", "16"
        for name in groups:
            clean = graph.nodes.new("CompositorNodeDenoise")
            graph.links.new(layers.outputs["Combined_" + name], clean.inputs["Image"])
            graph.links.new(layers.outputs["Denoising Albedo"], clean.inputs["Albedo"])
            graph.links.new(layers.outputs["Denoising Normal"], clean.inputs["Normal"])
            clean.inputs["Prefilter"].default_value = "Fast"
            file.file_output_items.new("RGBA", name)
            graph.links.new(clean.outputs[0], file.inputs[name])
        if kind == "day":
            for name in ("Alpha", "Mist"):
                file.file_output_items.new("FLOAT", name)
                graph.links.new(layers.outputs[name], file.inputs[name])
        return graph, file

    def render(self, path, glow=False):
        """Writes path.day.exr, path.night.exr and, for a turn, path.glow.exr; path.json says where the camera was."""
        scene = self.scene
        wide = scene.render.resolution_x
        # All its layers do not fit in memory at once, so a large all-round picture is made in two halves
        # that overlap a little; mix.py joins them.
        parts = ("-left", "-right") if scene.camera.data.type == "PANO" and wide > 2000 else ("",)
        for kind in ("day", "night", "glow") if glow else ("day", "night"):
            if all(os.path.exists(f"{path}.{kind}{part}.exr") for part in parts):
                continue
            for obj in self.suns:
                obj.hide_render = kind != "day"
            for obj in self.night_lights:
                obj.hide_render = kind != "night"
            self.background.inputs["Strength"].default_value = self.brightness if kind == "day" else 0
            self.set_glass(self.glass[kind == "glow"])
            scene.cycles.samples = {"day": self.samples * 3 // 2, "night": self.samples, "glow": 32}[kind]
            scene.compositing_node_group, file = self.graphs[kind]
            for part in parts:
                final = f"{path}.{kind}{part}.exr"
                if os.path.exists(final):
                    continue
                if part:
                    scene.cycles.tile_size = 4096  # One piece on the graphics card, no detour over the disk.
                    scene.render.use_border = scene.render.use_crop_to_border = True
                    scene.render.border_min_y, scene.render.border_max_y = 0, 1
                    scene.render.border_min_x = 0 if part == "-left" else 0.5 - OVERLAP / wide
                    scene.render.border_max_x = 1 if part == "-right" else 0.5 + OVERLAP / wide
                file.directory, file.file_name = os.path.dirname(path), f"{os.path.basename(path)}.{kind}{part}.draft"
                for _ in range(4):
                    bpy.ops.render.render()
                    made = [f for f in os.listdir(os.path.dirname(path)) if f.startswith(os.path.basename(path) + f".{kind}{part}.draft")]
                    draft = os.path.join(os.path.dirname(path), made[0]) if made else ""  # Nothing at all is written when memory is very short.
                    if made and whole(draft):
                        break
                    self.progress(f"{os.path.basename(path)} {kind}{part} was cut short, again")
                    scene.render.use_persistent_data = False  # From now on it lets go of the scene before saving: a little slower, but whole.
                else:
                    raise RuntimeError(f"cannot save {final}")
                os.replace(draft, final)
                if part:
                    self.progress(f"done {os.path.basename(path)} {kind}{part}")
        camera = scene.camera
        with open(path + ".json", "w") as f:
            json.dump({"turn": [list(r) for r in camera.matrix_world.to_3x3()], "lens": camera.data.lens / camera.data.sensor_width,
                       "shift": camera.data.shift_y, "round": camera.data.type == "PANO"}, f)
        self.progress("saved " + os.path.basename(path))

    def paint_skies(self, folder):
        """Each hour's sky as a panorama."""
        os.makedirs(folder, exist_ok=True)
        stage = bpy.data.scenes.new("sky painter")
        stage.render.engine = "CYCLES"
        stage.cycles.samples, stage.cycles.device = 4, "GPU"
        stage.cycles.use_denoising = stage.cycles.use_adaptive_sampling = False
        stage.render.resolution_x, stage.render.resolution_y = 2048, 1024
        stage.render.image_settings.file_format = "OPEN_EXR"
        data = bpy.data.cameras.new("panorama")
        data.type, data.panorama_type = "PANO", "EQUIRECTANGULAR"
        camera = bpy.data.objects.new("panorama", data)
        camera.rotation_euler = (math.pi / 2, 0, 0)  # Looks north, along y.
        stage.collection.objects.link(camera)
        stage.camera = camera
        plain = self.scene.world
        for name, (look, sun, _, _) in {**HOURS, "base": (_day | {"glow_strength": 0}, None, 0, 0)}.items():
            path = os.path.join(folder, name + ".exr")
            if os.path.exists(path):
                continue
            stage.world = plain.copy()
            stage.world.node_tree.nodes[self.background.name].inputs["Strength"].default_value = self.brightness
            looks.paint_sky(stage.world, look, looks.direction(*sun_at(SUNS[sun])) if sun else None)
            stage.render.filepath = path
            bpy.ops.render.render(write_still=True, scene=stage.name)
        with open(os.path.join(folder, "hours.json"), "w") as f:
            json.dump(table(), f)
        self.progress("saved skies")
