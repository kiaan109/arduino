# site

Example landing page built on Next.js (App Router) + TypeScript + Tailwind CSS v4,
with a shadcn-style `components/ui` structure, styled per the
[`design-md/cinematic`](../design-md/cinematic/runway.md) aesthetic from the
`design-md` reference library, and featuring an integrated WebGPU/TSL hero
component (`hero-futuristic.tsx`).

## Getting started

```bash
npm install
npm run dev
```

Open <http://localhost:3000>.

## Project setup notes

This project already has TypeScript, Tailwind, and a shadcn-compatible
structure — nothing to bootstrap. For reference, here's how it was set up
and why, in case you're replicating this in a project that's missing one of
these pieces:

- **TypeScript / Tailwind CSS v4**: scaffolded via
  `create-next-app --typescript --tailwind --eslint --app --src-dir`.
- **shadcn project structure**: `npx shadcn@latest init` could not be run in
  the environment this was built in — outbound network access to
  `ui.shadcn.com` was blocked by network policy. The CLI's output was
  reproduced by hand instead:
  - `components.json` — points `ui` alias at `src/components/ui`, `utils`
    at `src/lib/utils`, style `new-york`, base color `neutral`.
  - `src/lib/utils.ts` — the standard `cn()` helper (`clsx` + `tailwind-merge`).
  - CSS variables for the shadcn tokens (`--background`, `--primary`,
    etc.) added to `src/app/globals.css` under `@theme inline`, mapped to
    the cinematic-dark palette from `design-md/cinematic/runway.md`.
  - `src/components/ui/button.tsx` — a standard shadcn `Button` with `cva`
    variants, added as the first primitive.

  If you have network access, prefer running `npx shadcn@latest init` for
  real — it keeps `components.json` in sync with the CLI's own registry and
  is the supported way to add further components (`npx shadcn@latest add
  <name>`).

- **Default components path**: `src/components/ui`. This *is* the shadcn
  default, and it matters to keep it there even though this project's
  layout is otherwise free-form — the CLI, every shadcn registry item, and
  every code sample assume `@/components/ui/<name>` resolves. Moving it
  means patching the import path in every component you copy in by hand,
  forever, instead of once in `components.json`.

## `hero-futuristic` component

`src/components/ui/hero-futuristic.tsx` (and the near-identical
`demo.tsx`) render a full-bleed WebGPU hero: a Three.js TSL (Shading
Language) node graph drives a depth-mapped dot-matrix image reveal, a
red scanline, and bloom post-processing, composited via
`THREE.PostProcessing` and `@react-three/fiber`'s WebGPU renderer path.

Behind the canvas, `BackgroundBlobs` renders two large blurred radial
gradients (magenta / cyan, matching the cinematic accent colors) animated
with the `blob-move` / `blob-move-alt` keyframes in `globals.css` so they
continuously drift and rescale — a lightweight CSS effect layered under the
GPU canvas rather than another draw call.

**Dependencies**: `three`, `@react-three/fiber`, `@react-three/drei`.
Pinned to `three@0.171.0` — `0.185.x` (latest at the time of writing) throws
`Failed to execute 'createView' on 'GPUTexture' … not of type
'GPUTextureComponentSwizzle'` in current Chromium; 0.171.0 does not hit
that code path. Revisit the pin next time `three` is upgraded.

**Texture assets**: `TEXTUREMAP`/`DEPTHMAP` in the component point at the
original demo's hosted color image + matching depth map
(`i.postimg.cc`). They're a functionally-coupled pair — the shader reads
the depth map to drive the dot-reveal mask — so they weren't swapped for
generic Unsplash photos; a decorative photo without a real matching depth
map would just look wrong. Unsplash stock photos are used instead for the
page's own decorative imagery (the showcase section).

**Verifying it renders**: this component requires a browser with WebGPU
(recent Chrome/Edge, or Safari Technology Preview). It was verified against
a production build; the surrounding page (nav, gradient title, blobs, CTA,
button) renders correctly even without GPU access — `THREE.WebGPURenderer`
failing to acquire a device only takes down the canvas itself, not the
page, since there's no error boundary wrapping just the `<Canvas>` forcing
a full-tree unmount.

## Where it's used

`src/app/page.tsx` composes the page: a fixed blurred nav, the
`hero-futuristic` hero, a features grid, a showcase section, a CTA, and a
footer — all styled from the same cinematic-dark tokens the hero already
uses, so the generated hero doesn't look bolted onto a generic template.
