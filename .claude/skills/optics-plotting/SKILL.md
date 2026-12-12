---
name: optics-plotting
description: Use when plotting optical or electromagnetic data, such as PSF or intensity maps, phase maps, field components, spectra, efficiency, or convergence sweeps. Covers colormaps, color ranges, axes, comparisons, and export.
---

# Optics Plotting

A figure must not suggest more than the data shows. Choose the encoding from the kind of quantity.

## Colormaps and ranges

| Quantity | Colormap | Range |
|---|---|---|
| Intensity, PSF, amplitude | `viridis`, `inferno`, or `cividis` | From zero. For side lobes, a log scale with the floor stated |
| Phase | `twilight` (cyclic) | Fixed to one full period, such as -π to π. Mask where the amplitude is near zero |
| Signed field, difference, error | `RdBu_r` (diverging) | Symmetric, so zero is the center color |

Do not use `jet` or other rainbow maps.

## Axes and data

- Label every axis and colorbar with the quantity and unit. Say what a normalized value is divided by.
- Keep the physical aspect ratio of spatial maps. Set `extent` to the outer pixel edges and check `origin`.
- Do not interpolate maps to look finer than the sampling (`interpolation="nearest"`).
- Mark the computed points on spectra and sweeps. Do not smooth unless you say how.
- Plot convergence as error on a log axis, with the tolerance as a line.
- Do not wrap or unwrap phase without saying which.

## Comparisons

- Panels that are compared share axis limits, color range, and normalization. No per-panel autoscale.
- Show the difference in its own panel when it is too small to see side by side.

## Captions

State the wavelength, polarization, plane (z position), normalization, and for efficiency what it is divided by. Say "simulated" or "measured".

## Export

Use SVG or PDF for line plots, and PNG at the final size (300 dpi or more for print) for dense maps. Save the data and the script next to the figure. Open the exported file and check that labels are readable and not clipped.

## Matplotlib example

`E` is a complex 2D field indexed `[y, x]`. `extent` is `[x_min, x_max, y_min, y_max]` in µm.

```python
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm

intensity = np.abs(E) ** 2
intensity = intensity / intensity.max()
floor = 1e-4
phase = np.ma.masked_where(intensity < floor, np.angle(E))

fig, (a, b) = plt.subplots(1, 2, sharex=True, sharey=True, layout="constrained")
common = dict(extent=extent, origin="lower", interpolation="nearest")
im = a.imshow(np.clip(intensity, floor, None), cmap="inferno", norm=LogNorm(floor, 1), **common)
fig.colorbar(im, ax=a, label="Intensity / peak", shrink=0.7)
cmap = plt.get_cmap("twilight").with_extremes(bad="0.5")
im = b.imshow(phase, cmap=cmap, vmin=-np.pi, vmax=np.pi, **common)
fig.colorbar(im, ax=b, label="Phase (rad), gray: masked", shrink=0.7)
for ax in (a, b):
    ax.set_xlabel("x (µm)")
a.set_ylabel("y (µm)")
fig.savefig("field.png", dpi=300)
```
