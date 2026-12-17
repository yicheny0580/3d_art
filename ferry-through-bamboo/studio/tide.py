"""Short exposure of a crossing sea. Wind and the ferry disturb one continuous surface."""

from math import cos, sin, tau
from random import Random

import numpy as np
from forms import D, M, Mesh, S, linear_motion, obj


def wake(u, v, speed, sections):
    """Approximate the displacement and aeration in the vessel's frame at mid-shutter."""

    def bell(t):
        return np.exp(-np.square(t))

    stations, radii = np.asarray(sections).T
    d = stations[-1] - u
    aft = stations[0] - u
    span = np.abs(v)
    clearance = span - np.interp(u, stations, radii)
    # Run-up against the immersed stem, a hollow below the shoulder and
    # a second, much lower lift as the afterbody narrows.
    pressure = (
        0.39 * bell((d - 1.12) / 2.15)
        - 0.092 * bell((d - 6.85) / 3.05)
        + 0.063 * bell((aft + 2.19) / 2.37)
    )
    head = pressure * bell(clearance / 1.39) * np.clip(d + 1, 0, 1)
    # Farther out, the crest peels away. Its broken edge follows the
    # existing wind sea. Keep most of the middle strake in dark water.
    run = np.maximum(0, d)
    streak = np.sin(2.9 * u + 1.83 * v + 0.76 * np.sin(4.8 * v - 1.9 * u))
    eddy = np.sin(6.63 * v + 3.68 * u + 1.25 * np.sin(3.92 * u - 2.18 * v))
    sep = 3.85 * (1 - np.exp(-run / 3.81)) + 0.329 * run
    crest = span - sep + 0.065 * streak + 0.052 * eddy
    reach = np.exp(-run / 13.2) * np.clip((d - 1.02) / 3.71, 0, 1)
    front = reach * bell(crest / (0.51 + 0.042 * run))
    head += (0.255 + 0.028 * eddy + 0.037 * streak) * front
    head -= 0.094 * reach * bell((crest + 1.68) / 0.94)
    # Low transverse train behind the transom. The screw wash widens
    # downstream with streaks of entrained air tapering into patches.
    back = np.maximum(aft, 0)
    k = 9.81 / speed**2
    trail = np.clip(aft + 0.68, 0, 1) * np.exp(-back / 24.2)
    spread = span / (3.15 + 0.14 * back)
    head += 0.114 * trail * bell(spread) * np.cos(k * (back - 0.049 * v * v) - 0.56)
    wash = trail * bell((spread + 0.057 * streak) ** 2)
    head += wash * (0.062 * eddy + 0.047 * streak)
    # Air is concentrated where a face can actually turn over. This field
    # controls diffuse colour, roughness and the breakup of mirror reflections.
    slip = bell((clearance - 0.19) / 0.53) * bell((d - 1.95) / 3.42) * np.clip(d + 0.49, 0, 1)
    # Lift the outboard lip and corrugate just the breaking part of the wave.
    lip = slip * bell((clearance - 0.33 + 0.095 * eddy) / 0.28)
    folds = np.sin(18.3 * u + 15.2 * v + 2.6 * streak) * np.sin(12.08 * u - 9.61 * v + eddy)
    head += (0.115 + 0.052 * streak) * lip
    head += (0.064 * folds + 0.029 * eddy) * (slip + front + 0.68 * wash)
    air = (1.22 * slip + 1.16 * front + 0.89 * wash) * (
        0.87 + 0.141 * streak + 0.17 * eddy + 0.21 * folds
    )
    carry = np.clip(0.3 * reach * bell(crest / 2.7) + 3.3 * air + 4.2 * np.abs(head), 0, 1)
    return head, air, carry


def shutter(ob, coords, velocity):
    """Linearize short motion about frame 2, using one signed shape key."""
    ob.shape_key_add(name="Mid-exposure")
    flow = ob.shape_key_add(name="Tide & wake", from_mix=False)
    flow.data.foreach_set("co", (coords + velocity / S.render.fps).astype(np.float32).ravel())
    flow.slider_min = -1
    for frame in range(1, 4):
        flow.value = frame - 2
        flow.keyframe_insert(data_path="value", frame=frame)
    linear_motion(ob.data.shape_keys)
    S.frame_set(2)


def spindrift(g, coords, air, u, v, heading, speed):
    """Break a small fraction of the aerated bow crest into thrown droplets."""
    rng = Random(21142)
    m, velocity = Mesh(), []
    a, b = cos(heading), sin(heading)
    for j, i in np.argwhere((u > 10.5) & (air > 0.77) & (coords[:, :, 2] > 0.097)):
        if rng.random() > 0.16 * air[j, i]:
            continue
        x, y, h = coords[j, i]
        across = 1 if v[j, i] > 0 else -1
        lift = rng.uniform(0.28, 1.36)
        for _ in range(rng.randint(5, 16)):
            up = lift * rng.uniform(0.6, 1.15)
            dt = rng.random() * 2 * up / 9.81
            out = across * rng.uniform(0.26, 1.7)
            along = rng.uniform(-1.65, 0.29)
            dx, dy = along * a - out * b, along * b + out * a
            pos = (x + dx * dt, y + dy * dt, h + up * dt - 4.905 * dt * dt)
            radius = 0.0019 + 0.0083 * rng.random() ** 2.6
            first = len(m.v)
            m.ball(pos, (radius, radius, 1.21 * radius), "Aerated spray", 5, 3)
            velocity.extend([(a * speed + dx, b * speed + dy, up - 9.81 * dt)] * (len(m.v) - first))
    if m.v:
        ob = m.build("浪花  /  Bow spray", g)
        shutter(ob, np.asarray(m.v), np.asarray(velocity))


def channel(g, origin, heading, speed, sections):
    # Resolve the passage between the bank and the hull. Stretch the outer
    # rings into open water so there is no coincident flat plane under a trough.
    x, y = np.meshgrid(
        np.r_[-1250, -91, -64:-26:0.28, -26:26:813j, 52, 1250],
        np.r_[14, 36, 45:102:0.1, 102:145:801j, 170, 2500],
    )
    z = np.zeros_like(x)
    dx, dy = z.copy(), z.copy()
    vx, vy, vz = z.copy(), z.copy(), z.copy()
    r = Random(9082)
    # A long crossing swell and shorter, oblique wind seas. The horizontal
    # components pull the crests up into steeper faces and open out the troughs.
    for count, short, long, bearing, spread, slope in (
        (6, 5.1, 10.3, -0.57, 0.32, 0.027),
        (9, 1.4, 4.7, 0.33, 0.51, 0.024),
        (14, 0.49, 1.39, 0.19, 0.74, 0.016),
        (13, 0.28, 0.67, -0.91, 0.61, 0.011),
    ):
        for j in range(count):
            k = tau / (short * (long / short) ** ((j + r.random()) / count))
            theta = r.uniform(bearing - spread, bearing + spread)
            a, b = sin(theta), cos(theta)
            phase = k * (a * x + b * y) + r.random() * tau
            amp = slope * r.uniform(0.68, 1.29) / k
            rise = amp * np.cos(phase)
            drift = amp * np.sin(phase)
            z += rise
            dx -= a * drift * 0.87
            dy -= b * drift * 0.87
            # First-order orbital motion over the short interval centred on frame 2.
            omega = (9.81 * k) ** 0.5
            vx -= a * rise * omega * 0.87
            vy -= b * rise * omega * 0.87
            vz -= drift * omega

    # Taper in the distance. Smooth shading preserves the small reflected
    # fragments of the real lamps as the camera skims across the faces.
    fade = np.clip(np.minimum(x + 64, 26 - x) / 3, 0, 1) * np.clip((50 - abs(y - 95)) / 7, 0, 1)
    x += dx * fade
    y += dy * fade
    air = np.zeros_like(z)
    if sections:
        a, b = cos(heading), sin(heading)
        u = a * (x - origin.x) + b * (y - origin.y)
        v = a * (y - origin.y) - b * (x - origin.x)
        height, air, carry = wake(u, v, speed, sections)
        z += height
        vx += (speed * a - vx) * carry
        vy += (speed * b - vy) * carry
        vz *= 1 - carry
    coords = np.stack((x, y, z * fade), axis=-1)
    ids = np.arange(x.size, dtype=np.int32).reshape(x.shape)
    loops = np.stack((ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]), axis=-1)
    mesh = D.meshes.new("Cross sea")
    mesh.materials.append(M["Sea"])
    mesh.vertices.add(x.size)
    mesh.vertices.foreach_set("co", coords.astype(np.float32).ravel())
    mesh.loops.add(loops.size)
    mesh.loops.foreach_set("vertex_index", loops.ravel())
    mesh.polygons.add(loops.size // 4)
    mesh.polygons.foreach_set("loop_start", np.arange(0, loops.size, 4, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(loops.size // 4, dtype=bool))
    field = mesh.attributes.new("Entrained air", "FLOAT", "POINT")
    field.data.foreach_set("value", (air * fade).astype(np.float32).ravel())
    mesh.update()
    water = obj("航道  /  the sound", mesh, g)
    # The broken crest follows the hull as the far swells travel ashore.
    shutter(water, coords, np.stack((vx, vy, vz), axis=-1) * fade[:, :, None])
    if sections:
        spindrift(g, coords, air, u, v, heading, speed)
    return water
