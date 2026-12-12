---
name: data-viewer-ux
description: Use when building or changing an interactive HTML viewer for scientific or optical data, such as field or PSF maps, spectra, parameter sweeps, or design comparisons. Covers layout, interaction, data loading, accuracy, accessibility, and testing. Not for explanatory diagram pages.
---

# Data Viewer UI/UX

A viewer helps someone answer a question about data. Write that question down first, for example "which design has lower side lobes at 532 nm". Leave out controls that do not help answer it.

For colormaps, color ranges, and units, follow the [optics-plotting](../optics-plotting/SKILL.md) skill.

## Delivery

- One self-contained HTML file that works when opened from disk. No CDN, web font, analytics, or other network request: the data may be confidential.
- `fetch` of a neighboring file fails on `file://`. Embed small data, or load files with a file picker and drag and drop.
- Ask before adding a library. If one is approved, inline it and keep its license notice.

## Layout

- The data view is the largest element. Controls sit beside it, grouped by what they change.
- Keep the current state visible: file name, wavelength, plane, normalization, scale (linear or log), and color range.
- Start with a useful view. Do not require setup before anything appears.

## Interaction

- Show x, y, and value with units under the cursor.
- Zoom and pan, with one action to reset.
- Link compared views: same zoom, cursor position, and color range.
- A line cut through the cursor position answers most "how wide" and "how high" questions.
- Keep the color range fixed while stepping through wavelengths or planes, unless the user turns on autoscale.
- Sliders also accept a typed value.
- Respond at once. For slow work, show progress and keep the page usable, for example with a Web Worker.

## Accuracy

- Draw maps without smoothing (`imageSmoothingEnabled = false`) and keep the physical aspect ratio.
- Read values from the original data, not from screen pixels or a downsampled copy. Say when the display is downsampled.
- Show NaN and missing values in a distinct color. Never draw them as zero.
- Exported images include the colorbar, units, and state.

## Accessibility and errors

- Every control works with the keyboard, has a visible focus, and has a text label.
- Do not show a difference by color alone.
- Handle no data, loading, and a bad file. Say what was expected and what was found.
- Insert text from data files with `textContent`, not `innerHTML`.

## Before you deliver

- Load synthetic data with a known, asymmetric pattern. Check orientation, axis values, units, and cursor readout against it.
- Try the largest expected file, a narrow window, and keyboard-only use.
- Open the page in a browser and check the console and network panels: no errors, no external requests.
- If you could not open it in a browser, say the page is untested.
