"""Export the stage design and outline data for Blender. Units: m."""

import json
from pathlib import Path
import freetype
import numpy as np
from plan import placement, SOURCE, WALL

HERE = Path(__file__).resolve().parent
names = "趙錢孫李周吳鄭王馮陳褚衛蔣沈韓楊朱秦尤許何呂施張孔曹嚴華金魏陶姜戚謝鄒喻柏水竇章雲蘇潘梁"[
    :44
]
face = freetype.Face("/System/Library/Fonts/Supplemental/Songti.ttc", index=1)
face.set_pixel_sizes(0, 480)


def outline(name):
    face.load_char(name, freetype.FT_LOAD_NO_HINTING)
    rings = []

    def pt(p):
        return np.array([p.x, p.y], float)

    def move(a, _):
        rings.append([pt(a)])

    def line(a, _):
        rings[-1].append(pt(a))

    def conic(a, b, _):
        p = rings[-1][-1]
        for t in np.linspace(0, 1, 6)[1:]:
            rings[-1].append((1 - t) ** 2 * p + 2 * t * (1 - t) * pt(a) + t**2 * pt(b))

    def cubic(a, b, c, _):
        p = rings[-1][-1]
        for t in np.linspace(0, 1, 8)[1:]:
            rings[-1].append(
                (1 - t) ** 3 * p
                + 3 * t * (1 - t) ** 2 * pt(a)
                + 3 * t * t * (1 - t) * pt(b)
                + t**3 * pt(c)
            )

    face.glyph.outline.decompose(
        move_to=move, line_to=line, conic_to=conic, cubic_to=cubic
    )
    a = np.vstack(rings)
    origin = 0.5 * (a.max(axis=0) + a.min(axis=0))
    size = (a.max(axis=0) - a.min(axis=0)).max()
    return [
        np.round((np.asarray(r) - origin) / size, 6).tolist()
        for r in rings
        if len(r) > 2
    ]


P = placement()
assert len(names) == len(P)
cam = [0.0, -3.7, 0.98]
target = [0.0, WALL, 1.017]


def stop():
    k = (SOURCE[2] - 2.106) / (SOURCE[2] - P[-1, 2])
    return (SOURCE + k * (P[-1, :3] - SOURCE)).tolist()


model = dict(
    camera=cam,
    target=target,
    fov=30.15,
    wall=WALL,
    key=SOURCE.tolist(),
    stop=stop(),
    orientation=np.loadtxt(HERE / "positions.csv", delimiter=",")[:, 5].tolist(),
    layout=P.tolist(),
    names=names,
    glyphs=[outline(c) for c in names],
)
(HERE / "construction.json").write_text(json.dumps(model, ensure_ascii=False))
print("Prepared", len(P), "prisms and", len(names), "outlines")
