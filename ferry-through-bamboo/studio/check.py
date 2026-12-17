"""Read-only regression checks for the Waterline shot. All coordinates in metres."""

from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def require(condition, message):
    if not condition:
        raise ValueError(message)


def maps():
    for name in ("passage", "return", "vapour", "enamel", "oxidation", "culm"):
        path = Path(__file__).parent / "maps" / f"{name}.png"
        image = bpy.data.images.get(path.name)
        require(image and image.packed_file, f"{path.name}: missing packed image")
        require(image.packed_file.data == path.read_bytes(), f"{path.name}: packed/source mismatch")
    print("Six packed maps match the source files.")


def passengers(scene, ship):
    seats = scene.objects["客座  /  Moquette, piping and cotton covers"]
    require(seats.parent == ship and not seats.hide_render, "Check the seat assembly")
    # Each upholstered cushion has a single level top cap in saloon.backrest().
    caps = {
        p.index
        for p in seats.data.polygons
        if abs(p.center.z - 2.078) < 0.001
        and p.normal.z > 0.999
        and seats.material_slots[p.material_index].name in {"Indigo moquette", "Worn moquette"}
    }
    require(len(caps) == 165, f"Found {len(caps)} cushion tops, expected 165")
    figures = [
        o
        for o in scene.objects
        if o.get("Geometry") == "Photographic bas-relief for starboard view"
    ]
    require(len(figures) == 7, f"Expected seven passenger/crew reliefs, found {len(figures)}")
    occupied = set()
    for person in figures:
        require(
            person.parent == ship and not person.hide_render, f"{person.name}: check attachment"
        )
        if not person.name.startswith("客座"):
            continue
        # Each seated relief's origin is its cushion anchor. Probe the actual upholstery.
        origin = seats.matrix_world.inverted() @ person.matrix_world.translation
        hit, point, _, face = seats.ray_cast(origin + Vector((0, 0, 0.2)), (0, 0, -1))
        require(hit and face in caps, f"{person.name}: no seat cushion under anchor")
        require(abs(point.z - origin.z) < 0.025, f"{person.name}: anchor is off seat height")
        require(face not in occupied, f"{person.name}: two people on the same cushion")
        occupied.add(face)
    require(len(occupied) == 4, f"Found {len(occupied)} occupied cushions, expected four")
    print("Four seat anchors on distinct cushions out of 165. Seven reliefs attached.")


def waterline(scene, hull):
    water = scene.objects["航道  /  the sound"]
    require(not hull.hide_render and not water.hide_render, "Hull or water hidden")
    inverse = water.matrix_world.inverted()
    down = inverse.to_3x3() @ Vector((0, 0, -1))
    # Bracket the intersection on both sides, away from the bow, stern and rub rail.
    # A fully dry lower sample or a submerged upper one invalidates this shot.
    for x in (-12, 0, 12):
        for side in (-1, 1):
            for z in (-0.75, 0.55):
                label = f"hull station x={x}, side={side}, local z={z}"
                hit, p, _, _ = hull.ray_cast((x, side * 8, z), (0, -side, 0))
                require(hit, f"{label}: missing plating")
                world = hull.matrix_world @ p
                start = inverse @ (world + Vector((0, 0, 4)))
                hit, q, _, _ = water.ray_cast(start, down)
                require(hit, f"{label}: no water surface")
                height = world.z - (water.matrix_world @ q).z
                require(height * z > 0, f"{label}: unexpected height above water {height:.3f} m")
    print("Water surface bracketed at six hull stations.")


def pan(scene, ship):
    render = scene.render
    require(
        render.use_motion_blur and render.motion_blur_position == "CENTER", "Check shutter mode"
    )
    half = render.motion_blur_shutter / 2
    require(0 < half <= 1, "Shutter must fit within the animated interval")
    points = []
    try:
        for time in (2 - half, 2 + half):
            scene.frame_set(int(time), subframe=time - int(time))
            target = ship.matrix_world @ Vector((3.88, -3.33, 2.9))
            uv = world_to_camera_view(scene, scene.camera, target)
            require(
                uv.z > 0 and 0 < uv.x < 1 and 0 < uv.y < 1, "Cabin tracking point outside frame"
            )
            points.append((target, uv))
    finally:
        scene.frame_set(2)
    distance = (points[1][0] - points[0][0]).length
    delta = points[1][1] - points[0][1]
    drift = Vector((delta.x * render.resolution_x, delta.y * render.resolution_y)).length
    pixels = drift * render.resolution_percentage / 100
    print(f"Shutter travel {distance * 100:.2f} cm, cabin target drift {pixels:.2f} px")
    require(distance > 0, "Stationary vessel")
    require(drift / render.resolution_x < 2 / 5408, "Check tracking camera and ship motion")


if __name__ == "__main__":
    scene = bpy.context.scene
    require(scene.frame_current == 2 and scene.camera, "Expected frame 2 and an active camera")
    hull = scene.objects["01   船体   /   Plating, sheer, fenders & deck gear"]
    ship = hull.parent
    require(ship is not None, "Detached hull")
    maps()
    passengers(scene, ship)
    waterline(scene, hull)
    pan(scene, ship)
