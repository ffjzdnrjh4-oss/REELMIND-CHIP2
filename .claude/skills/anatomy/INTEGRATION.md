# Anatomy integration in REELMIND

Imported from the official upstream project: https://github.com/wheresryan22/anatomy

- Upstream skill: https://github.com/wheresryan22/anatomy/blob/main/SKILL.md
- Upstream license: MIT; original license text is retained in this folder.
- Core skill instructions, drawing kit, motion/3D/WebGL/print references, and core helper scripts are stored alongside this document.
- This is a project-local copy. It becomes available to Claude Code when this repository is opened as the working project. If Claude Code is already running, run `/reload-skills` or restart the session.
- Invoke with `/anatomy`, for example: `/anatomy explain the REELMIND marker encoding, decoding and validation pipeline as an interactive isometric machine`.

## Output and display

Anatomy generates HTML/SVG (optionally WebGL) artifacts in the project workspace. To interact with the result, open the generated HTML file in a browser. The Claude chat itself does not become an embedded live 3D canvas. A PNG or PDF can also be generated for static viewing/printing.

## Runtime requirements

- Node.js 20.10 or later.
- Chrome or Chromium is required for the skill's browser-based visual checks; the basic figure build uses the provided Node scripts.
- No external API key is required.
- The optional React/Next.js path has separate framework requirements; use the framework-free HTML path for the first REELMIND figures.

## Import scope

This project copy contains the upstream `SKILL.md`, MIT license, README/changelog, drawing kit, core references and core helper scripts. Generated binary gallery previews/PDFs and the full upstream test/example corpus have not been copied into this repository; use upstream gallery for examples. Do not describe this as a byte-for-byte clone of the full upstream repository.

## Recommended first use

Create an interactive model of REELMIND's own experiment pipeline (asset → marker encoder → media transformations → detector → evidence gates H0–H5 → analytics) before using it to explain the internals of Instagram. Keep the model's factual claims tied to project evidence and clearly label unverified Instagram internals as hypotheses.
