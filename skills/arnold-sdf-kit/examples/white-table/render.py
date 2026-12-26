"""Renders one example.

    python3 render.py egg 236                 one frame, graded, to out/egg_0236.jpg
    python3 render.py egg 236 --size 540      the same, small and quick
    python3 render.py egg 236 --scene         only writes scenes/egg_0236.ass, which needs no Arnold
    python3 render.py egg 0-239               every frame, then out/egg.mp4
"""
import argparse
import multiprocessing
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + '/common')

# how each clip is developed: stops brighter, contrast, colour, grain
LOOK = {'egg': (0.10, 1.20, 1.10, 0.006), 'velcro': (0.35, 1.20, 1.12, 0.006), 'balloon': (0.0, 1.20, 1.12, 0.006)}
LOOK.update(shadow=(0.0, 1.20, 1.05, 0.006), ice=(0.0, 1.20, 1.08, 0.006))
PLAIN = (0.0, 1.20, 1.10, 0.006)


def write_scene(job):
    """The .ass for one frame. The meshes go into cache/ under the hash of what is in them, so frames share them."""
    name, frame, size = job
    import where, clips, core

    scene, settings = clips.CLIPS[name][1](frame)
    scene.opt['abort_on_license_fail'] = False  # without a licence Arnold adds a watermark
    if size:
        settings['res'] = (size, size)
    core.ass(scene, f'{HERE}/scenes/{name}_{frame:04d}.ass', f'out/{name}_{frame:04d}.exr', **settings)


def kick(name, frame):
    """Runs in this folder, because the scene names its meshes from here."""
    command = [os.environ['ARNOLD_ROOT'] + '/bin/kick', '-l', 'built', '-i', f'scenes/{name}_{frame:04d}.ass']
    log = subprocess.run(command + ['-dw', '-dp', '-v', '2', '-nostdin'], cwd=HERE, capture_output=True, text=True)
    text = log.stdout + log.stderr
    print('\n'.join(line for line in text.splitlines() if 'ERROR' in line or 'WARNING' in line)[:3000])
    if log.returncode:
        sys.exit(f'kick ended with code {log.returncode}')


def develop(name, frame):
    """The picture as 8-bit RGB: lens, film curve, grain."""
    import cv2, numpy as np, OpenEXR
    from film import film, bytes_

    channels = OpenEXR.File(f'{HERE}/out/{name}_{frame:04d}.exr').channels()
    key = 'RGBA' if 'RGBA' in channels else 'RGB' if 'RGB' in channels else None
    pixels = channels[key].pixels if key else np.stack([channels[c].pixels for c in 'RGB'], 2)
    stops, contrast, colour, grain = LOOK.get(name, PLAIN)
    linear = np.asarray(pixels, np.float32)[..., :3]
    picture = bytes_(film(linear, stops, contrast, colour, seed=frame + 1, g=grain), frame)
    if name in ('lock', 'velcro') and picture.shape[1] == 1080:  # these two carry captions
        import where, importlib

        picture = np.vstack([importlib.import_module('captions_' + name).strip(frame / 24), picture])
    cv2.imwrite(f'{HERE}/out/{name}_{frame:04d}.jpg', picture[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])


if __name__ == '__main__':
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument('name')
    ask.add_argument('frames', help='236, or 0-239')
    ask.add_argument('--size', type=int, default=0, help='pixels along a side; 1080 if left out')
    ask.add_argument('--scene', action='store_true', help='stop once the scene is written')
    a = ask.parse_args()
    first, last = (a.frames.split('-') * 2)[:2] if '-' in a.frames else (a.frames, a.frames)
    for folder in ('out', 'scenes', 'cache'):
        os.makedirs(f'{HERE}/{folder}', exist_ok=True)
    for frame in range(int(first), int(last) + 1):
        # a fresh process for every scene: some keep OpenMP threads alive, which must not meet a fork
        maker = multiprocessing.get_context('spawn').Process(target=write_scene, args=((a.name, frame, a.size),))
        maker.start()
        maker.join()
        if maker.exitcode:
            sys.exit(f'frame {frame}: the scene could not be made')
        if a.scene:
            print(f'scenes/{a.name}_{frame:04d}.ass')
            continue
        kick(a.name, frame)
        develop(a.name, frame)
        print(f'out/{a.name}_{frame:04d}.jpg', flush=True)
    if not a.scene and int(last) > int(first):
        movie = ['ffmpeg', '-y', '-loglevel', 'error', '-r', '24', '-start_number', first]
        movie += ['-i', f'{HERE}/out/{a.name}_%04d.jpg', '-frames:v', str(int(last) - int(first) + 1)]
        movie += ['-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
        subprocess.run(movie + [f'{HERE}/out/{a.name}.mp4'], check=True)
        print(f'out/{a.name}.mp4')
