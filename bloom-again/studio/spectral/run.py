# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "mitsuba==3.9.1",
#   "drjit==1.5.0",
#   "numpy==2.5.5",
#   "scipy==1.18.1",
#   "openimageio==3.2.3.0",
# ]
# ///
"""Render the Mitsuba 3 edition of Bloom, Again. See ./bloom render --help."""

import argparse
import hashlib
import os
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCENE = ROOT / 'Bloom Again.blend'
BUILD = ROOT / 'build' / 'mitsuba'
BLENDER = ROOT / 'studio' / 'blender'


def cache_for_scene(scene):
    # Keep a separate set of geometry, photon maps and negatives for each study.
    path = scene.resolve()
    if path == SCENE:
        return BUILD
    key = hashlib.sha256(os.fsencode(path)).hexdigest()[:16]
    return BUILD / 'scenes' / key


def command(*args):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True)


def blender(scene, script, *args):
    command(BLENDER, '--disable-autoexec', scene, '-P', HERE / script, '--', *args)


def python(script, *args):
    command(sys.executable, '-u', HERE / script, *args)


def needs(inputs, outputs):
    return not all(file.is_file() for file in outputs) or max(
        file.stat().st_mtime for file in inputs
    ) > min(file.stat().st_mtime for file in outputs)


def spectra():
    data = BUILD / 'spectra.zip'
    if not data.exists():
        tmp = data.with_suffix('.part')
        command(
            'curl',
            '-fLsS',
            '--retry',
            '2',
            'https://ndownloader.figshare.com/files/37688025',
            '-o',
            tmp,
        )
        tmp.replace(data)
    if hashlib.md5(data.read_bytes()).hexdigest() != '43e5506ec496fad30666196d6ca7ae8a':
        raise ValueError(f'Expected the original Shrestha et al. archive at {data}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', type=Path, default=SCENE)
    parser.add_argument('--proof', action='store_true', help='896 × 1024 preview')
    parser.add_argument('--refresh', action='store_true', help='recompute geometry and caustics')
    parser.add_argument(
        '--controls',
        action='store_true',
        help='compare photon maps with polarization or dispersion disabled, then exit',
    )
    options = parser.parse_args()
    scene = options.scene.resolve()
    cache = cache_for_scene(scene)
    os.environ['BLOOM_MITSUBA_CACHE'] = str(cache)
    cache.mkdir(parents=True, exist_ok=True)
    if scene.stat().st_size < 1024:
        raise ValueError('Download the original project with git lfs pull.')
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        os.environ.setdefault('MI_VARIANT', 'llvm_ad_spectral')
    spectra()
    meshes = [
        cache / (f + '.npy')
        for f in ('vertices', 'normals', 'triangles', 'material', 'base', 'surface', 'relief')
    ]
    meshes.append(cache / 'scene.json')
    if options.refresh or needs([scene, HERE / 'export.py'], meshes):
        blender(scene, 'export.py')
    if options.refresh or needs(meshes + [HERE / 'relief.py'], [cache / 'shading.npy']):
        python('relief.py')
    if options.refresh or needs(
        meshes + [HERE / 'optics.py', HERE / 'caustics.py'],
        [cache / 'flux.npy', cache / 'photons.txt'],
    ):
        python('caustics.py', '--millions', 300)
    if options.controls:
        for flag in ('plain', 'fixed'):
            python('caustics.py', '--control', flag)
        return
    stem, height, spp, cup = (
        ('proof', 1024, 64, 128) if options.proof else ('negative', 4096, 192, 512)
    )
    python('render.py', '--height', height, '--spp', spp, '--cup-spp', cup, '--name', stem)
    python('finish.py', stem)
    blender(scene, 'print.py', stem)
    print('Saved', cache / (stem + '.png'))


if __name__ == '__main__':
    main()
