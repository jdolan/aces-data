#!/usr/bin/env python3
"""
Paints aces/water, the rivers' and ponds' water, as the eye sees it from a hundred metres up and from a
kilometre: a tile of rippled water that repeats without a seam, its normal and specular maps, the
shimmer that runs over it, and the sky it reflects, by the angle it is seen at.

    water.py OUT_DIR [--size 1024] [--seed 1]

writes OUT_DIR/water.jpg, water_norm.jpg, water_spec.jpg, water_fx.png and water_sky.png. Nothing here is
drawn from another image: every texel is computed, so the water is free of any licence but aces's.

- The ripples are a height field made from a spectrum of short waves, a river's: a wind across a fetch
  of a few hundred metres raises nothing longer than a metre or two, and the spectrum peaks at about
  a metre and falls away steeply to ripples of twenty centimetres; a capillary ripple is too fine to see
  from the air. Their phases are
  random, and the field is the inverse Fourier transform of them, so that it repeats with the tile.
  Their normals are its slopes, a light breeze's, and they light the water and catch the sun.
- The water's own colour, its diffuse map, is a river's of the Somme or the Meuse: dark, a muddy olive
  grey, and nearly even. It is what is seen looking down into the water, where it reflects little.
- The sky is what is seen across the water, which reflects more of it the lower the eye: the Fresnel
  reflectance of water, from 2% looking straight down to all of it at the horizon. water_sky.png is
  read as an environment map, whose rows run from the reflection of the eye straight up, looking
  straight down, at the top, to the horizon at the middle, as the renderer's `envmap` lays them; its
  alpha is the reflectance, and its colour a pale sky, which the light of the level dims at dusk.
- The shimmer is the crests of another field of ripples, a net of thin bright lines, warped and scrolled over the
  water so that it moves.

aces/water's tile spans the image's size in texels of 1/39.37 of a unit (terrainfu's WATER_SCALE), so
1024 texels span 26 m. quemap reads the size when it compiles a map: a change of size changes the
tile only in the maps compiled after it.
"""

import argparse
import os

import numpy as np
from PIL import Image

# a unit is a metre, and the water's texels are an inch: 1024 of them span 26 m
TEXEL = 0.0254

# the peak of the ripples' spectrum, and the shortest and longest it holds, in metres
PEAK = 1.0
SHORTEST = 0.2
LONGEST = 6.0

# the root mean square of the ripples' slope: a light breeze's on open water is about 0.12
SLOPE = 0.12

# the wind's heading, and the share of the ripples that run with it rather than every way
WIND = np.radians(30.0)
WIND_SHARE = 0.4

# the water's colour, sRGB, and how far its tone strays about it over the tile
COLOR = (38, 46, 39)
COLOR_VARIATION = 0.04

# the sky it reflects, sRGB: pale, and grey enough for an overcast day
SKY = (178, 190, 202)

# the reflectance of water seen straight down, Schlick's F0 for an index of 1.33
F0 = 0.02


def wavenumbers(size: int):
  k = 2.0 * np.pi * np.fft.fftfreq(size, d=TEXEL)
  kx, ky = np.meshgrid(k, k)
  return kx, ky, np.hypot(kx, ky)


def ripples(size: int, rng: np.random.Generator, peak: float = PEAK, shortest: float = SHORTEST,
            longest: float = LONGEST):
  """
  Returns a height field of ripples that repeats with the tile, and its slopes along x and y, which the
  spectrum gives exactly, in metres per metre.
  """
  kx, ky, k = wavenumbers(size)
  kp = 2.0 * np.pi / peak

  with np.errstate(divide="ignore", invalid="ignore"):
    spectrum = k ** -4.5 * np.exp(-1.25 * (kp / k) ** 2)
    spectrum[k == 0] = 0.0

  # the shortest and longest, gently: a hard edge would ring
  spectrum *= np.exp(-(k * shortest / (2.0 * np.pi)) ** 4)
  spectrum *= 1.0 - np.exp(-(k * longest / (2.0 * np.pi)) ** 4)

  # a share runs with the wind, the rest every way
  with np.errstate(invalid="ignore"):
    along = np.nan_to_num((kx * np.cos(WIND) + ky * np.sin(WIND)) / k)
  spectrum *= (1.0 - WIND_SHARE) + WIND_SHARE * along ** 4

  amplitude = np.sqrt(spectrum)
  coefficients = amplitude * (rng.standard_normal(k.shape) + 1j * rng.standard_normal(k.shape))

  height = np.real(np.fft.ifft2(coefficients))
  dx = np.real(np.fft.ifft2(1j * kx * coefficients))
  dy = np.real(np.fft.ifft2(1j * ky * coefficients))

  scale = SLOPE / np.sqrt(np.mean(dx ** 2 + dy ** 2))
  return height * scale, dx * scale, dy * scale


def smooth_noise(size: int, rng: np.random.Generator, wavelength: float):
  """
  Returns noise that repeats with the tile, of features about the wavelength in metres across, scaled
  to a standard deviation of 1.
  """
  _, _, k = wavenumbers(size)
  kw = 2.0 * np.pi / wavelength
  spectrum = np.exp(-(k / kw) ** 2)
  spectrum[0, 0] = 0.0
  field = np.real(np.fft.ifft2(np.sqrt(spectrum) * (rng.standard_normal(k.shape) + 1j * rng.standard_normal(k.shape))))
  return field / field.std()


def encode(values) -> np.ndarray:
  return np.clip(np.round(values), 0, 255).astype(np.uint8)


def to_linear(srgb):
  c = np.asarray(srgb, dtype=np.float64) / 255.0
  return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(linear):
  c = np.clip(linear, 0.0, 1.0)
  return 255.0 * np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def diffuse(size: int, rng: np.random.Generator) -> np.ndarray:
  # the water's tone strays a little over the tile, by its silt, in patches of several metres, which
  # repeat too seldom to be seen as a pattern
  tone = 1.0 + COLOR_VARIATION * smooth_noise(size, rng, 6.0)
  linear = to_linear(COLOR)[None, None, :] * tone[:, :, None]
  return encode(to_srgb(linear))


def normals(dx, dy) -> np.ndarray:
  # the surface's normal is (-dh/dx, -dh/dy, 1); the image's rows run down, as its t does
  n = np.stack([-dx, dy, np.ones_like(dx)], axis=-1)
  n /= np.linalg.norm(n, axis=-1, keepdims=True)
  return encode(127.5 + 127.5 * n)


def specular(size: int, height) -> np.ndarray:
  # water reflects evenly; its crests, a little more broken, a little less
  crest = (height - height.mean()) / height.std()
  value = 200.0 - 12.0 * np.clip(crest, 0.0, 3.0)
  return encode(np.repeat(value[:, :, None], 3, axis=-1))


def shimmer(size: int, rng: np.random.Generator) -> np.ndarray:
  # the crests of another field of ripples: thin bright lines where it crosses its mean, which net the
  # water as the light on a ruffled surface does
  height, _, _ = ripples(size, rng, peak=1.2, shortest=0.3, longest=4.0)
  height /= height.std()
  alpha = np.clip(1.0 - np.abs(height) / 0.12, 0.0, 1.0) ** 2
  rgba = np.zeros((size, size, 4))
  rgba[:, :, :3] = 255.0
  rgba[:, :, 3] = 255.0 * alpha
  return encode(rgba)


def sky(size: int = 256) -> np.ndarray:
  # the row's v is 0.5 - r.z * 0.5, of the reflection r of the eye about the water's normal: r.z is the
  # cosine of the angle the eye meets the water at. The lower half, of reflections downward, never
  # shows on water, and mirrors the upper so that the image wraps without a seam
  v = (np.arange(size) + 0.5) / size
  cosine = np.clip(1.0 - 2.0 * np.minimum(v, 1.0 - v), 0.0, 1.0)
  reflectance = F0 + (1.0 - F0) * (1.0 - cosine) ** 5
  rgba = np.zeros((size, size, 4))
  rgba[:, :, :3] = np.asarray(SKY, dtype=np.float64)[None, None, :]
  rgba[:, :, 3] = 255.0 * reflectance[:, None]
  return encode(rgba)


def main():
  p = argparse.ArgumentParser(description="Paints aces/water: its texture, normal and specular maps, shimmer and sky.")
  p.add_argument("out", help="the directory to write the images to, e.g. target/aces/textures/aces")
  p.add_argument("--size", type=int, default=1024, help="the tile's size in texels, an inch each (default 1024, 26 m)")
  p.add_argument("--seed", type=int, default=1, help="the seed of the ripples and the silt")
  args = p.parse_args()

  rng = np.random.default_rng(args.seed)
  height, dx, dy = ripples(args.size, rng)

  os.makedirs(args.out, exist_ok=True)
  Image.fromarray(diffuse(args.size, rng)).save(os.path.join(args.out, "water.jpg"), quality=92)
  Image.fromarray(normals(dx, dy)).save(os.path.join(args.out, "water_norm.jpg"), quality=95)
  Image.fromarray(specular(args.size, height)).save(os.path.join(args.out, "water_spec.jpg"), quality=92)
  Image.fromarray(shimmer(args.size, rng), "RGBA").save(os.path.join(args.out, "water_fx.png"), optimize=True)
  Image.fromarray(sky(), "RGBA").save(os.path.join(args.out, "water_sky.png"), optimize=True)


if __name__ == "__main__":
  main()
