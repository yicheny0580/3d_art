"""Run in Blender background mode, from an empty file. See README for invocations."""

import argparse
import os
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(BASE))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
from forms import D, S, group
from rain import squall
from surfaces import marine, plants
from weather import ASPECT, FOCAL, FOCUS, FSTOP, SHUTTER, camera, shore, sky


def renderer(w, samples):
    S.name = "林中渡   /   Between Islands"
    r = S.render
    r.engine = "CYCLES"
    r.resolution_percentage = 100
    r.resolution_x = w
    r.resolution_y = round(w / ASPECT)
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "16" if w >= 3000 else "8"
    r.image_settings.compression = 24
    r.film_transparent = False
    S.unit_settings.system = "METRIC"
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    S.view_settings.exposure = -0.812
    S.view_settings.gamma = 1.0
    c = S.cycles
    c.samples = samples
    c.max_bounces = 8
    c.transparent_max_bounces = 20
    c.transmission_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_denoising = True
    c.denoising_prefilter = "ACCURATE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.009 if w >= 3000 else 0.035
    c.adaptive_min_samples = min(samples, 48 if w >= 3000 else 12)
    c.sample_clamp_indirect = 5.0
    c.pixel_filter_type = "BLACKMAN_HARRIS"
    c.filter_width = 1.22
    c.blur_glossy = 0.47
    c.seed = 7653
    c.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if sys.platform == "darwin" and not os.environ.get("CPU"):
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == "METAL"
        if any(d.use for d in prefs.devices):
            c.device = "GPU"


def save_scene(file):
    file.parent.mkdir(parents=True, exist_ok=True)
    S.render.filepath = "//Waterline.png"
    S["Work"] = "林中渡 / Between Islands"
    S["Site"] = "Original seascape evoking the Zhoushan archipelago. No surveyed location."
    S["Study"] = (
        "Single-camera Cycles still, frame 2 of 3. The adjacent transforms supply the shutter interval."
    )
    S["Lens"] = f"36 × 20.25 mm · {FOCAL:g} mm · f/{FSTOP:g} · 1/{SHUTTER} s · pan at {FOCUS:g} m"
    S["Figures"] = "Seven photographic reliefs with generated textures for the starboard view."
    S["Vessel"] = (
        "Original coastal ferry study inspired by a May 2008 photograph of the Dongji at Miaozihu"
    )
    for im in D.images:
        if im.source == "FILE" and im.size[0] > 0:
            if not im.packed_file:
                im.pack()
            im.filepath_raw = "//studio/maps/" + im.name
            for pack in im.packed_files:
                pack.filepath = im.filepath_raw
    for o in S.objects:
        if o.name.startswith("Drizzle"):
            o.display_type = "WIRE"
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    for scr in D.screens:
        for a in scr.areas:
            if a.type == "VIEW_3D":
                sp = a.spaces.active
                sp.overlay.show_overlays = False
                sp.clip_end = 4800
                sp.region_3d.view_perspective = "CAMERA"
                sp.region_3d.view_camera_zoom = 16
                sp.shading.color_type = "MATERIAL"
                sp.shading.light = "STUDIO"
                sp.shading.show_cavity = True
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True, copy=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=int, default=5408)
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--save")
    p.add_argument("--output")
    p.add_argument("--stage", choices=["sky", "ship", "full"], default="full")
    p.add_argument("--quick", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    start = time.time()
    renderer(args.width, args.samples)
    camera(group("01   /   取景   ·   Lens"))
    plants()
    sky(group("02   /   残云   ·   East"))
    coast = group("03   /   岸线   ·   Passage")
    ship = None
    sections = None
    if args.stage != "sky":
        from ferry import vessel, wet_stations

        marine()
        ship = vessel(group("04   /   客渡   ·   Passenger ferry"))
        sections = wet_stations()
    shore(coast, sections)
    if args.stage == "full":
        from grove import populate

        populate(group("05   /   毛竹   ·   Phyllostachys"), args.quick)
    squall(group("06   /   风雨   ·   Night rain"), ship)
    from optics import finish

    finish()
    print(
        "COMPILED",
        len(S.objects),
        "objects",
        sum(len(m.polygons) for m in D.meshes),
        "faces",
        S.cycles.device,
        f"{time.time() - start:.1f}s",
        flush=True,
    )
    if args.save:
        save_scene(ROOT / args.save)
    if args.output:
        (ROOT / args.output).parent.mkdir(parents=True, exist_ok=True)
        S.render.filepath = str(ROOT / args.output)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
