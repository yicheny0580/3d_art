"""Denoise the scene-linear Mitsuba film before the original compositor."""

import argparse
import ctypes as ct
import os
from pathlib import Path

import numpy as np
import OpenImageIO as oiio

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get('BLOOM_MITSUBA_CACHE', ROOT / 'build' / 'mitsuba'))
RESOURCES = Path(
    os.environ.get('BLENDER_RESOURCES', '/Applications/Blender.app/Contents/Resources')
)


def denoise(image):
    # Use the Open Image Denoise library installed with Blender (OIDN 2).
    lib = ct.CDLL(os.environ.get('OIDN_LIBRARY', str(RESOURCES / 'lib/libOpenImageDenoise.dylib')))
    ptr, txt, size = ct.c_void_p, ct.c_char_p, ct.c_size_t

    def fn(name, ret, *types):
        f = getattr(lib, 'oidn' + name)
        f.argtypes = types
        f.restype = ret
        return f

    device = fn('NewDevice', ptr, ct.c_int)(1)

    def check():
        msg = txt()
        if fn('GetDeviceError', ct.c_int, ptr, ct.POINTER(txt))(device, ct.byref(msg)):
            raise RuntimeError(msg.value)

    fn('CommitDevice', None, ptr)(device)
    check()
    filt = fn('NewFilter', ptr, ptr, txt)(device, b'RT')
    out = np.empty_like(image)
    try:
        attach = fn(
            'SetSharedFilterImage', None, ptr, txt, ptr, ct.c_int, size, size, size, size, size
        )
        for name, buf in [(b'color', image), (b'output', out)]:
            attach(filt, name, buf.ctypes.data, 3, buf.shape[1], buf.shape[0], 0, 0, 0)
        fn('SetFilterBool', None, ptr, txt, ct.c_bool)(filt, b'hdr', True)
        fn('CommitFilter', None, ptr)(filt)
        check()
        fn('ExecuteFilter', None, ptr)(filt)
        check()
    finally:
        fn('ReleaseFilter', None, ptr)(filt)
        fn('ReleaseDevice', None, ptr)(device)
    return out


def save(array, file, dtype):
    img = oiio.ImageBuf(np.ascontiguousarray(array))
    if not img.write(str(file), dtype):
        raise RuntimeError(img.geterror())


def finish(stem):
    src = oiio.ImageBuf(str(CACHE / (stem + '.exr')))
    raw = src.get_pixels(oiio.FLOAT)[:, :, :3].copy()
    # Rare high-energy paths through the cup can carry just one wavelength.
    # Reject only isolated radiance spikes before OIDN spreads their colour.
    # Keep the unmodified Monte Carlo estimates in the original float EXR.
    from scipy.ndimage import maximum_filter

    peak = np.max(raw, axis=2)
    window = np.ones((3, 3), dtype=bool)
    window[1, 1] = False
    adjacent = maximum_filter(peak, footprint=window, mode='mirror')
    y, x = np.where(peak > 2.4 * adjacent + 0.14)
    pad = np.pad(raw, ((1, 1), (1, 1), (0, 0)), mode='reflect')
    dy, dx = np.where(window)
    raw[y, x] = np.median(pad[y[:, None] + dy, x[:, None] + dx], axis=1)
    print(f'Rejected {len(x)} isolated samples across {peak.size} pixels')
    a = denoise(np.maximum(raw, 0.0))
    save(a, CACHE / (stem + '-clean.exr'), oiio.FLOAT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('stem')
    finish(parser.parse_args().stem)
