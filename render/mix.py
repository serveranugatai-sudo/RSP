"""Mixes the layers from hours.py into finished pictures, one folder for each hour.

Run with Blender's own Python, which has the colour tools:
python mix.py LAYERS_DIR SKIES_DIR FRAMES_DIR [--only NAME,NAME] [--watch]
--watch keeps going until a file called "done" appears in LAYERS_DIR.
"""
import glob
import json
import os
import sys
import time

import numpy as np
import OpenImageIO as oiio
import PyOpenColorIO as ocio

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import temple

layers_dir, skies_dir, out = sys.argv[1:4]
only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
share, shares = [int(n) for n in sys.argv[sys.argv.index("--share") + 1].split("/")] if "--share" in sys.argv else (0, 1)
hours = json.load(open(os.path.join(skies_dir, "hours.json")))
# Skylight reaches the ground from every side at the ends of the day, more than its colour alone suggests.
FILL = {"night": 1.5, "dawn": 2.0, "sunrise": 1.7, "golden": 1.15, "sunset": 1.8, "dusk": 1.7}
config = ocio.Config.CreateFromFile(glob.glob(os.path.join(os.path.dirname(sys.executable), "..", "..", "datafiles", "colormanagement", "config.ocio"))[0])


def film(exposure):
    """The same AgX film look the scene uses."""
    group = ocio.GroupTransform()
    group.appendTransform(ocio.ExposureContrastTransform(exposure=exposure, style=ocio.EXPOSURE_CONTRAST_LINEAR, pivot=0.18))
    view = ocio.LegacyViewingPipeline()
    view.setDisplayViewTransform(ocio.DisplayViewTransform(src="scene_linear", display="sRGB", view="AgX"))
    view.setLooksOverrideEnabled(True)
    view.setLooksOverride("AgX - Medium High Contrast")
    return config.getProcessor(group).getDefaultCPUProcessor(), view.getProcessor(config, config.getCurrentContext()).getDefaultCPUProcessor()


def read(path):
    """The layers in a file, by name, as they are lit (linear)."""
    file, found, part = oiio.ImageInput.open(path), {}, 0
    while file.seek_subimage(part, 0):  # Every layer is a part of its own.
        for i, name in enumerate(file.spec().channelnames):
            layer, _, channel = name.rpartition(".")
            if i == 0:
                pixels = file.read_image(part, 0, 0, file.spec().nchannels, "float")
            found.setdefault(layer or "picture", {})[channel] = pixels[..., i]
        part += 1
    file.close()
    return {k: np.stack([v[c] for c in "RGB"], -1) if "R" in v else next(iter(v.values()))[..., None] for k, v in found.items()}


OVERLAP = 32  # As in hours.py.


def read_view(path):
    """A view's layers; large all-round pictures come in two halves."""
    if os.path.exists(path + ".exr"):
        return read(path + ".exr")
    left, right = read(path + "-left.exr"), read(path + "-right.exr")
    return {k: np.concatenate([left.pop(k)[:, :-OVERLAP], right.pop(k)[:, OVERLAP:]], 1) for k in list(left)}


skies = {}
for name in (*hours, "base"):
    skies[name] = read(os.path.join(skies_dir, name + ".exr"))
    skies[name] = next(v for v in skies[name].values() if v.shape[-1] == 3)
TALL, WIDE = skies["base"].shape[:2]
up = np.sin(np.pi / 2 - (np.arange(TALL) + 0.5) / TALL * np.pi)
weight = np.where(up > 0, 0.4 + 0.6 * up, 0) * np.sqrt(1 - up * up)
light = {name: (sky.mean(1) * weight[:, None]).sum(0) / weight.sum() for name, sky in skies.items()}


# From the ground most of a view lies in shade, so its daylight pictures are taken brighter, as by eye.
IN_SHADE = {"night": 0.0, "dawn": 0.2, "dusk": 0.2, "sunrise": 1.0, "sunset": 0.4, "golden": 0.9}
BY_DAY = ("morning", "forenoon", "noon", "afternoon", "golden")


def rays(view, width, height):
    x = ((np.arange(width) + 0.5) / width - 0.5) / view["lens"]
    y = ((0.5 - (np.arange(height) + 0.5) / height) * height / width + view["shift"]) / view["lens"]
    way = np.stack([*np.meshgrid(x, y), np.full((height, width), -1.0)], -1)
    if view.get("round"):
        turn, rise = np.meshgrid(((np.arange(width) + 0.5) / width - 0.5) * 2 * np.pi, (0.5 - (np.arange(height) + 0.5) / height) * np.pi)
        way = np.stack([np.sin(turn) * np.cos(rise), np.sin(rise), -np.cos(turn) * np.cos(rise)], -1)
    way = way @ np.array(view["turn"]).T
    way /= np.linalg.norm(way, axis=-1, keepdims=True)
    across = (np.arctan2(way[..., 0], way[..., 1]) / (2 * np.pi) + 0.5) * WIDE - 0.5
    down = np.clip((0.5 - np.arcsin(way[..., 2]) / np.pi) * TALL - 0.5, 0, TALL - 1.001)
    x0, y0 = np.floor(across).astype(int), np.floor(down).astype(int)
    return x0 % WIDE, (x0 + 1) % WIDE, y0, (across - x0)[..., None].astype("f4"), (down - y0)[..., None].astype("f4")


def behind(sky, at):
    x0, x1, y0, fx, fy = at
    return (sky[y0, x0] * (1 - fx) + sky[y0, x1] * fx) * (1 - fy) + (sky[y0 + 1, x0] * (1 - fx) + sky[y0 + 1, x1] * fx) * fy


def save(path, pixels, exposure):
    if exposure not in films:
        films[exposure] = film(exposure)
    pixels = np.ascontiguousarray(np.maximum(pixels, 0), dtype=np.float32)
    for step in films[exposure]:
        step.applyRGB(pixels)
    grain = np.random.default_rng(1).random(pixels.shape[:2] + (1,), dtype=np.float32) - 0.5  # Hides banding in the sky.
    pixels = np.clip(pixels * 255 + 0.5 + grain, 0, 255).astype(np.uint8)
    draft = path[:-4] + ".draft.png"
    file = oiio.ImageOutput.create(draft)
    spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], 3, "uint8")
    spec["png:compressionLevel"] = 3
    file.open(draft, spec)
    file.write_image(pixels)
    file.close()
    os.replace(draft, path)


films = {}


def mix(name):
    path = os.path.join(layers_dir, name)
    view = json.load(open(path + ".json"))
    day, night = read_view(path + ".day"), read_view(path + ".night")
    night.setdefault("indoors", np.zeros_like(night["lamps"]))  # Older renders count these with the lamps.
    height, width = day["sky"].shape[:2]
    at, alpha = rays(view, width, height), np.clip(day["Alpha"], 0, 1)
    stone = temple.mask(name, width, height)
    for hour, mood in hours.items():
        target = os.path.join(out, hour, name + ".png")
        if os.path.exists(target) and os.path.getmtime(target) > os.path.getmtime(path + ".json"):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        sky = light[hour] / light["base"] * FILL.get(hour, 1)
        if view.get("round") and hour in BY_DAY:
            sky = sky * 1.9 * (light[hour].mean() / light[hour]) ** 0.6  # The eye gets used to open shade: less blue, less dark.
        picture = day["sky"] * sky.astype("f4")
        if mood["sun"] and any(mood["sun_color"]):
            picture = picture + day[mood["sun"]] * np.float32(mood["sun_color"])
        lamplight = night["lamps"] * mood["lamps"] + night["rooms"] * mood["rooms"] + night["indoors"] * mood["indoors"]
        picture = picture + lamplight
        if hour == "night":
            picture = picture + night["moon"]
        haze = np.clip(day["Mist"], 0, 1) * mood["haze_limit"]
        picture = picture * (1 - haze) + np.float32(mood["haze"]) * haze * alpha + behind(skies[hour], at) * (1 - alpha)
        if stone:
            picture = temple.colour(picture, stone, mood["exposure"], lamplight * (hour not in BY_DAY))  # No yellow by day, from lamps that stay on.
        save(target, picture, mood["exposure"] + (IN_SHADE.get(hour, 1.3) if view.get("round") else 0))
    if os.path.exists(path + ".glow.exr"):
        target = os.path.join(out, "glow", name + ".png")
        if not os.path.exists(target) or os.path.getmtime(target) < os.path.getmtime(path + ".glow.exr"):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            save(target, read(path + ".glow.exr")["rooms"], 1.3)


finished = set()
while True:
    ending = os.path.exists(os.path.join(layers_dir, "done"))
    names = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(glob.escape(layers_dir), "*.json")))
    waiting = [n for i, n in enumerate(names) if n not in finished and (not only or n in only) and sum(map(ord, n)) % shares == share]
    for name in waiting:
        start = time.time()
        mix(name)
        finished.add(name)
        print(f"mixed {name} in {time.time() - start:.1f}s", flush=True)
    if not waiting:
        if ending or "--watch" not in sys.argv:
            break
        time.sleep(5)
