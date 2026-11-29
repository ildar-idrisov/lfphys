# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 lenses design (2026-11-29): how the screen images of S36 are computed and what they cost to ship.

One forward trace per set-up gives every screen position at once: rays leave each object pixel (a backlit, spectrally
defined picture, Lambertian) through a stratified grid over the lens's clear aperture, at several wavelengths, are
traced exactly through the lens (`lenstrace.py`), and after the last surface travel straight, so their crossings with
any screen plane are a linear step; the power each carries (radiance x projected solid angle x Fresnel x bulk) is
binned into the screen's pixels (a fixed physical window, so the image's size change is seen). Between the picture
and the lens a screen receives light from the whole half-space: its irradiance is the exact convolution of the
picture's radiance with the kernel z^2 / (pi (r^2 + z^2)^2) (a Lambertian plane onto a parallel plane), done here by
FFT for the budget only.

Measured: the CPU time per set-up, the photon-noise-free sampling noise (two independent pupil grids), the size of
the images as the atlas would store them (uint8 RGB, gzip; also 6-bit), and the flux balance (the light reaching a
plane behind the lens against the radiometric étendue). Output: s36_image_budget.txt (and s36_image_budget_strip.png
when PIL is available; it is not in the image, and no picture is kept in the repository).

Run (Docker, repository read-only; about 10-20 min of CPU):
  docker run --rm --name lf-ex3-dl-img --memory=6g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys:/lf/lfphys/sources/explore_EX3_lenses_2026-11-29 \
    -v $PWD:/lf:ro -v <out>:/out lfphys-viz python /lf/lfphys/sources/explore_EX3_lenses_2026-11-29/s36_image_budget.py \
    /out/s36_image_budget.txt
"""

from __future__ import annotations

import gzip
import math
import sys
import time

import numpy as np

from lfphys.tools import colour
import lenstrace as LT

LD = 587.5618
BK7 = LT.Medium("engine", "schott_n_bk7")
out = []


def say(*a):
    s = " ".join(str(x) for x in a)
    out.append(s)
    print(s, flush=True)


def picture(npx):
    """A spectral test picture on npx x npx pixels over 40 x 40 mm: an 'F' (white), a red, a green and a blue square,
    a fine grating of 1, 2 and 4 mm periods; returns weights of three smooth spectral bases per pixel."""
    W = np.zeros((npx, npx, 3))
    u = (np.arange(npx) + 0.5) / npx * 40.0 - 20.0  # mm, x to the right, y up (row 0 at the top)
    X, Y = np.meshgrid(u, -u)
    F = ((abs(X + 8) < 2) & (Y > -12) & (Y < 12)) | ((Y > 8) & (Y < 12) & (X > -10) & (X < 4)) | \
        ((Y > -2) & (Y < 2) & (X > -10) & (X < 0))
    W[F] = 1.0
    for (cx, cy, k) in ((10, 10, 0), (10, 0, 1), (10, -10, 2)):
        m = (abs(X - cx) < 3.5) & (abs(Y - cy) < 3.5)
        W[m, k] = 1.0
    for x0, per in ((-18, 1.0), (-14, 2.0), (2, 4.0)):
        m = (Y < -15) & (Y > -19) & (X > x0) & (X < x0 + 3 * per) & (np.mod(X - x0, per) < per / 2)
        W[m] = 1.0
    return W, u


def bases(lam):
    """Three smooth spectral transmittances (blue, green, red filters) times CIE illuminant A's shape (Planck 2856 K);
    the white parts transmit all three."""
    g = lambda c, s: np.exp(-0.5 * ((lam - c) / s) ** 2)
    planck = (lam * 1e-9) ** -5 / (np.exp(1.4388e-2 / (lam * 1e-9 * 2856.0)) - 1)
    planck = planck / planck.max()
    return np.stack([g(615, 40), g(535, 35), g(455, 30)], -1) * planck[..., None]  # red, green, blue order


def render(S, z_obj, npx, nr, na, lams, z_screens, win, nimg, jitter=0.0, seed=0):
    W, u = picture(npx)
    occupied = np.argwhere(W.sum(-1) > 0)
    rng = np.random.default_rng(seed)
    acc = np.zeros((len(z_screens), nimg, nimg, 3))  # XYZ
    dA_pix = (40.0 / npx) ** 2
    Apup = math.pi * S[0].semi ** 2
    zlen = S[0].z - z_obj
    flux_total = 0.0
    for lam in lams:
        B = bases(np.array([lam]))[0]  # 3
        rad = (W[occupied[:, 0], occupied[:, 1]] * B).sum(-1)  # spectral radiance per occupied pixel (arb.)
        for k0 in range(0, len(occupied), 400):
            idx = occupied[k0:k0 + 400]
            rr = rad[k0:k0 + 400]
            # a stratified pupil grid; with jitter > 0 every ray of every object pixel is moved at random within its
            # cell (independent per pixel), so that the sampling error is uncorrelated between object pixels
            gi, gj = np.meshgrid(np.arange(nr), np.arange(na), indexing="ij")
            shape = (len(idx), nr, na)
            U = 0.5 + (rng.uniform(-jitter, jitter, shape) if jitter else 0.0)
            V = 0.5 + (rng.uniform(-jitter, jitter, shape) if jitter else 0.0)
            rh = np.broadcast_to(np.sqrt((gi[None] + U) / nr), shape)
            aa = np.broadcast_to(2 * np.pi * (gj[None] + V) / na, shape)
            px = (S[0].semi * rh * np.cos(aa)).reshape(len(idx), -1)
            py = (S[0].semi * rh * np.sin(aa)).reshape(len(idx), -1)
            nP = px.shape[1]
            ox = u[idx[:, 1]]
            oy = -u[idx[:, 0]]
            P = np.stack([np.repeat(ox, nP), np.repeat(oy, nP), np.full(len(idx) * nP, z_obj)], 1)
            D = np.stack([px.ravel() - P[:, 0], py.ravel() - P[:, 1],
                          np.full(len(P), zlen)], 1)
            D /= np.linalg.norm(D, axis=1)[:, None]
            cos_t = D[:, 2]
            dOm = (Apup / nP) * cos_t ** 3 / zlen ** 2
            pw = np.repeat(rr, nP) * cos_t * dOm * dA_pix
            Pe, De, w, alive, _ = LT.trace(S, lam, P, D)
            pw = pw * w
            flux_total += pw[alive].sum() * float(colour.cmf(np.array([lam]), "y")[0])
            Pe, De, pw = Pe[alive], De[alive], pw[alive]
            cm = np.array([float(colour.cmf(np.array([lam]), c)[0]) for c in "xyz"])
            for iz, zs in enumerate(z_screens):
                H = LT.to_plane(Pe, De, zs)
                ix = np.floor((H[:, 0] + win / 2) / win * nimg).astype(int)
                iy = np.floor((win / 2 - H[:, 1]) / win * nimg).astype(int)
                ok = (ix >= 0) & (ix < nimg) & (iy >= 0) & (iy < nimg)
                img = np.zeros(nimg * nimg)
                np.add.at(img, iy[ok] * nimg + ix[ok], pw[ok])
                acc[iz] += img.reshape(nimg, nimg)[..., None] * cm
    return acc, flux_total


def to_rgb8(xyz, exposure):
    lin = np.clip(xyz @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040],
                                   [-0.4986, 0.0415, 1.0570]]) * exposure, 0, 1)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(srgb * 255).astype(np.uint8)


def main(path=None):
    S = LT.lens(-4.0, 100.0, -100.0, 8.0, 25.0, BK7)
    S = [LT.Surface(-4.5, math.inf, 10.0, LT.AIR, stop=True)] + S  # iris a = 10 mm before the lens
    z_obj = -300.0
    zi, _ = LT.image_plane(S, LD, z_obj)
    say(f"lens: N-BK7 biconvex R +-100, t 8, clear D 50 with an iris of a = 10 mm; object 40 x 40 mm at 300 mm; "
        f"paraxial image at {zi:.3f} mm from the middle (lambda_d)")
    z_screens = np.round(np.linspace(80.0, 260.0, 37), 3)  # 5 mm steps behind the lens
    lams = np.array([440.0, 470.0, 500.0, 530.0, 560.0, 590.0, 620.0, 650.0, 680.0])
    for npx, nr, na in ((96, 8, 16), (128, 12, 24)):
        t0 = time.process_time()
        acc, flux = render(S, z_obj, npx, nr, na, lams, z_screens, win=60.0, nimg=128)
        cpu = time.process_time() - t0
        say(f"object {npx}^2 px, pupil grid {nr} x {na} = {nr * na} rays per pixel per wavelength, 9 wavelengths: "
            f"CPU {cpu:.1f} s for {len(z_screens)} screen planes")
    # sampling noise: the same set-up with a jittered (independent) pupil grid
    iz_best = int(np.argmin(abs(z_screens - zi)))
    for nr, na in ((12, 24), (24, 48)):
        a1, _ = render(S, z_obj, 128, nr, na, lams, z_screens, win=60.0, nimg=128, jitter=0.5, seed=1)
        a2, _ = render(S, z_obj, 128, nr, na, lams, z_screens, win=60.0, nimg=128, jitter=0.5, seed=2)
        for iz in (0, iz_best, len(z_screens) - 1):
            a, b = a1[iz][..., 1], a2[iz][..., 1]
            m = a > 0.05 * a.max()
            say(f"   {nr * na} jittered rays per pixel per wavelength, screen {z_screens[iz]:.0f} mm: relative rms "
                f"difference of two independent samples (Y, lit pixels) {np.sqrt(np.mean(((a - b)[m] / a[m]) ** 2)):.4f} "
                f"(the error of one sample is this / sqrt 2)")
    acc = a1  # the last jittered render (24 x 48 = 1152 rays per pixel per wavelength): what the atlas would ship
    exposure = 1.0 / np.percentile(acc[iz_best][..., 1], 99.5)
    acc96, _ = render(S, z_obj, 128, 24, 48, lams, z_screens, win=60.0, nimg=96, jitter=0.5, seed=3)
    s96 = [len(gzip.compress((to_rgb8(acc96[iz], exposure) >> 2).tobytes(), 9)) for iz in range(len(z_screens))]
    say(f"images 96 x 96 RGB 6-bit per plane (1152 jittered rays): gzip {np.mean(s96) / 1024:.2f} kB mean, "
        f"{max(s96) / 1024:.2f} kB largest; 31 planes {np.mean(s96) * 31 / 1024:.0f} kB")
    sizes, sizes6 = [], []
    for iz in range(len(z_screens)):
        rgb = to_rgb8(acc[iz], exposure)
        sizes.append(len(gzip.compress(rgb.tobytes(), 9)))
        sizes6.append(len(gzip.compress((rgb >> 2).tobytes(), 9)))
    say(f"images 128 x 128 RGB uint8 per screen plane (1152 jittered rays; fixed 60 x 60 mm window, one exposure for the whole strip): "
        f"gzip {np.mean(sizes) / 1024:.1f} kB mean, {max(sizes) / 1024:.1f} kB largest; 6-bit {np.mean(sizes6) / 1024:.1f} kB; "
        f"a strip of {len(z_screens)} planes {sum(sizes) / 1024:.0f} kB (6-bit {sum(sizes6) / 1024:.0f} kB)")
    strip = np.stack([to_rgb8(acc[iz], exposure) for iz in range(len(z_screens))])
    say(f"   the strip as one blob (37 planes, 128^2, uint8, gzip): {len(gzip.compress(strip.tobytes(), 9)) / 1024:.0f} kB; "
        f"6-bit {len(gzip.compress((strip >> 2).tobytes(), 9)) / 1024:.0f} kB")
    small = strip.reshape(len(z_screens), 64, 2, 64, 2, 3).mean(axis=(2, 4)).round().astype(np.uint8)
    say(f"   the same strip at 64^2 (2 x 2 binned): {len(gzip.compress(small.tobytes(), 9)) / 1024:.0f} kB; 6-bit "
        f"{len(gzip.compress((small >> 2).tobytes(), 9)) / 1024:.0f} kB")
    # relative brightness along the strip (Y summed over the window)
    tot = acc[..., 1].sum(axis=(1, 2))
    peak = acc[..., 1].max(axis=(1, 2))
    for iz in range(0, len(z_screens), 4):
        say(f"   screen {z_screens[iz]:6.1f} mm: light in the window {tot[iz] / tot[iz_best]:.3f} of that at the image; "
            f"peak irradiance {peak[iz] / peak[iz_best]:.3f}")
    # before the lens: exact Lambertian-plane kernel, a screen 1, 3, 10 mm from the picture
    W, u = picture(128)
    Y = W @ np.array([0.30, 0.59, 0.11])
    du = u[1] - u[0]
    for zz in (0.5, 2.0, 5.0, 20.0):
        NN = 2048
        x = (np.arange(NN) - NN // 2) * du
        Xk, Yk = np.meshgrid(x, x)
        K = zz ** 2 / (math.pi * (Xk ** 2 + Yk ** 2 + zz ** 2) ** 2) * du * du
        pad = np.zeros((NN, NN))
        o = NN // 2 - 64
        pad[o:o + 128, o:o + 128] = Y
        E = np.real(np.fft.ifft2(np.fft.fft2(pad) * np.fft.fft2(np.fft.ifftshift(K))))[o:o + 128, o:o + 128]
        say(f"   screen {zz} mm in front of the picture (no lens): kernel captured {K.sum():.4f} of pi; contrast of the F "
            f"(max - min)/(max + min) in its box {(E.max() - E.min()) / (E.max() + E.min()):.3f}")
    if path:
        open(path, "w").write("\n".join(out) + "\n")
    try:
        from PIL import Image
        strip = np.concatenate([to_rgb8(acc[iz], exposure) for iz in range(0, len(z_screens), 4)], 1)
        Image.fromarray(strip).save(path.replace(".txt", "_strip.png"))
    except Exception as e:  # noqa: BLE001
        say(f"(no preview: {e})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
