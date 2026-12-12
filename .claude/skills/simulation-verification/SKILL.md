---
name: simulation-verification
description: Use before reporting, comparing, or optimizing on a result from a physics simulation: optics and electromagnetics (ray tracing, wave propagation, RCWA, FDTD, metasurface design), depth sensors (ToF, structured light, stereo), or other numerical physics. Checks conventions, convergence, energy balance, reference cases, and fabrication limits.
---

# Simulation Verification

A solver returns a plausible number even when the model is wrong or under-resolved. Show the evidence below before you trust it. Skip a check only when it cannot apply, and say which you skipped.

## 1. Fix the conventions first

Write these down before comparing any two numbers:

- Units of length, wavelength (vacuum or in the medium), and frequency.
- Time dependence, `exp(-iωt)` or `exp(+iωt)`. It sets the sign of phase and of the imaginary part of the index: `n + ik` or `n - ik`.
- Polarization (TE/TM, s/p, or x/y), angle of incidence, azimuth, and the incidence side.
- Phase reference plane.
- Source of the material data, and that it covers the whole wavelength range without extrapolation.

## 2. Reproduce a known case

Run the same script on a case with a known answer: a bare interface (Fresnel), a uniform film stack (transfer matrix), an empty cell, or a paraxial lens. A mismatch means a setup error. Fix it before going on.

## 3. Show convergence

Sweep each numerical setting until the quantity you report changes by less than the tolerance you need. State the tolerance before the sweep.

| Method | Sweep |
|---|---|
| RCWA | Fourier orders, layer slices for sloped walls, real-space grid for the permittivity |
| FDTD | mesh, run time or field decay, PML thickness and distance, monitor position |
| Wave propagation | sample pitch, window size and padding, phase step between samples (below π) |
| Ray tracing | ray count, pupil and field sampling, wavelengths |
| Monte Carlo rendering | samples per pixel, path depth, time-bin width, several seeds |
| Time stepping (other physics) | time step, mesh, solver tolerance |

Converge amplitude **and** phase. Check the hardest case in the range: shortest wavelength, largest angle, highest index contrast, smallest feature. Metals and TM polarization often converge slowly in RCWA.

## 4. Check the physics

- Sum all propagating diffraction orders. Lossless: R + T = 1. Lossy: compute absorption on its own and check R + T + A = 1.
- A passive structure cannot give R, T, or A below 0 or above 1.
- Energy balance does not prove convergence. A coarse model can conserve energy and still be wrong.
- Symmetric structures must give symmetric results, such as equal x and y response at normal incidence on a square pillar.
- Imaging cannot beat the diffraction limit: Strehl ratio is at most 1.
- For other physics, check the quantities that must be conserved (mass, momentum, energy, charge) and the limiting cases.

## 5. Metasurfaces and metalenses

- A unit-cell library assumes each cell sits among copies of itself. Check the assembled device, or a representative section, with a full-wave run.
- Define efficiency in full: what is integrated (focal spot radius, diffraction order) and what it is divided by (incident or transmitted power).
- Report efficiency together with the focal spot or point spread function. Phase error alone does not give either.

## 6. Optimization

- Evaluate the final design again at finer numerical settings than the optimizer used. Optimizers exploit discretization error.
- Check gradients against finite differences at a few points.
- Apply the fabrication limits: minimum width and gap, height, aspect ratio, sidewall angle.
- Perturb dimensions by the process tolerance and report the worst case, not only the nominal one.
- Try several starting points. Call a result the best found, not the optimum.

## 7. Depth sensors

- State whether depth means range along the ray or z along the optical axis.
- Check the geometry on a flat target at known distances: direct ToF `d = c t / 2`; indirect ToF `d = c φ / (4π f)`, which wraps every `c / (2 f)`; rectified stereo or structured light `z = f B / disparity`, with focal length and disparity in pixels.
- Check the radiometry: how signal and ambient light scale with distance, reflectance, aperture, and exposure.
- Keep renderer noise apart from sensor noise. Converge the render first, then add shot noise, dark counts, read noise, and timing jitter.
- List which effects are modeled and which are not: multipath, mixed pixels at edges, ambient light, SPAD pile-up and dead time, crosstalk, saturation.
- Report bias and precision separately, across distance and reflectance, with the fraction of valid pixels. Dropping hard pixels makes the error look smaller.

## Report

Give the result with its unit and the range it covers (wavelength, distance, or other), then: solver and version, conventions, reference case and its error, convergence sweep and tolerance, energy or other conservation balance, skipped checks. Say "simulated", and do not present it as measured. If convergence was not shown, call the result preliminary.
