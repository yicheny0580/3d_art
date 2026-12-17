"""The same 44 relief panels are used in Blender and every optical pass."""

import numpy as np
from plan import N, RECESS, BEND, ROUGH, ROOT, placement, fabricate
from curves import geometry

PATH = ROOT / "panels.npz"


def compute():
    layout = placement()
    corners, seat, params = fabricate(layout, N, "loss")
    params[:, 2] *= BEND
    for i, (x, y, z, yaw, w) in enumerate(layout):
        sa = slice(i * N * N, (i + 1) * N * N)
        v, top, edge = geometry(corners[sa], seat[sa], params[sa], 8)
        ca = np.cos(yaw)
        sn = np.sin(yaw)
        v[:, :2] = (v[:, :2] - np.float32([x, y])) @ np.array([[ca, -sn], [sn, ca]])
        if i == 0:
            local = []
        local.append(v)
    np.savez_compressed(
        PATH,
        corners=corners,
        seat=seat,
        params=params,
        n=N,
        roughness=ROUGH,
        depth=RECESS,
        verts=np.array(local),
        top=top,
        skirt=edge,
    )
    print("Panels:", len(layout), "faces per panel:", N * N)
    print(
        "max. Z",
        max(v[:, 2].max() for v in local),
        "min. free depth",
        np.min(corners[:, :, 2] - seat[:, None]),
    )


def install(objects, occlusion=False):
    import theatre as st

    with np.load(PATH) as d:
        q = d["corners"]
        b = d["params"]
        v, t, w = geometry(q, d["seat"], b, 12)
        coating = (
            st.matte([0.002] * 3)
            if occlusion
            else dict(
                type="roughconductor",
                distribution="beckmann",
                alpha=dict(type="mesh_attribute", name="face_alpha"),
                material="Al",
            )
        )
        objects["polished"] = st.mesh("Bowed faces", v, t, coating)
        if not occlusion:
            alpha = np.repeat(
                b[:, -1] * float(d["roughness"]), len(t) // len(b)
            ).astype("f")
            objects["polished"].add_attribute("face_alpha", 1, alpha)
        objects["sides"] = st.mesh(
            "Oxidized recesses", v, w, st.matte([0.020, 0.016, 0.012])
        )
        return q, b


if __name__ == "__main__":
    compute()
