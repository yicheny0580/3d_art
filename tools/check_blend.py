"""Run via art-check in a fresh background Blender. Inspect saved data without saving."""

from pathlib import Path

import bpy
import numpy as np


def finite(items, prop, width, label):
    values = np.empty(len(items) * width, np.float32)
    items.foreach_get(prop, values)
    if not np.isfinite(values).all():
        raise ValueError(f"{label}: NaN or Inf in {prop}")
    # Blender's single-coordinate setter clamps infinity to the float32 limit.
    limit = np.finfo(values.dtype).max
    if values.size and (values.max() == limit or values.min() == -limit):
        raise ValueError(f"{label}: saturated float32 value in {prop}")


def mesh_slots(mesh):
    finite(mesh.vertices, "co", 3, mesh.name)
    for layer in mesh.uv_layers:
        finite(layer.uv, "vector", 2, f"{mesh.name}/{layer.name}")
    # Slot bindings may differ between objects sharing the same mesh.
    indices = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", indices)
    return np.unique(indices)


def check_resources():
    packed = external = 0
    for block in [*bpy.data.libraries, *bpy.data.images]:
        if isinstance(block, bpy.types.Image):
            if not block.users or block.source in {"GENERATED", "VIEWER"}:
                continue
            if block.source in {"TILED", "SEQUENCE"}:
                print(f"[WARN] {block.name}: inspect {block.source} dependencies separately")
                continue
        if block.packed_file:
            if block.packed_file.size == 0:
                raise ValueError(f"empty packed asset {block.name}")
            packed += 1
        else:
            path = Path(bpy.path.abspath(block.filepath, library=block.library))
            if not path.is_file() or path.stat().st_size == 0:
                raise ValueError(f"missing external asset {block.name} at {path}")
            with path.open("rb") as stream:
                if stream.read(42).startswith(b"version https://git-lfs.github.com/spec/"):
                    raise ValueError(f"external asset {path} is a Git LFS pointer")
            external += 1
    return packed, external


def main():
    scene = bpy.context.scene
    if not scene.camera:
        print(f"[WARN] {scene.name}: no active camera. Check the intended render path.")
    packed, external = check_resources()
    slots = {}
    for obj in scene.objects:
        if not np.isfinite(np.asarray(obj.matrix_world)).all():
            raise ValueError(f"{obj.name}: non-finite transform")
        if obj.type != "MESH":
            continue
        if obj.data not in slots:
            slots[obj.data] = mesh_slots(obj.data)
        for index in slots[obj.data]:
            if not obj.material_slots and index == 0:
                continue  # Unassigned clay meshes are valid.
            if (
                index < 0
                or index >= len(obj.material_slots)
                or not obj.material_slots[index].material
            ):
                raise ValueError(f"{obj.name}: face references missing material slot {index}")
    print(
        f"[SCENE] {scene.name} frame {scene.frame_current}, {len(slots)} base meshes, "
        f"{packed} packed and {external} external assets"
    )


if __name__ == "__main__":
    main()
