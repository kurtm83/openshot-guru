# Measured traps of this OpenShot install

Every entry was measured on an OpenShot 3.4 / libopenshot 0.5.0 install (Windows;
install root resolved from `OPENSHOT_ROOT`, here
`C:\Program Files\OpenShot Video Editor`, with a patched `_openshot.pyd` under
`openshot-mcp\_runtime`). The behaviours are properties of that libopenshot build,
not of the OS, so they reproduce on any install of the same versions; the file
paths and the patched-extension detail are this box's. Each gives the symptom, the
cause, how to prove it, and what to do instead. Do not warn about these in advance
-- answer the question, and cite the trap when it is the explanation.

## 1. The `Caption` effect renders nowhere

**Symptom.** A caption is on the clip (green `C` badge, listed in Captions panel,
correct text and style), and no letters appear in the GUI preview at any playhead
position. Headless, the render process dies.

**Cause.** libopenshot's Caption path faults. Measured with
`openshot-mcp\tools\caption_probe.py` (where that project is installed), which
renders the same 3 s window five ways:

| variant | result |
|---|---|
| no caption | 668 KB file, fine |
| font `sans` | exit `-1073741819` (`0xC0000005`) |
| font `Arial` | exit `0xC0000005` |
| font `Segoe UI` | exit `0xC0000005` |

It is not a font-name problem, not a window-position problem, and not
headless-only: the GUI swallows the same fault, which is why the preview shows
nothing instead of crashing. An earlier reading that "video sources render
without the text" was an artefact of cues falling outside a 0.33 s sample clip.

**Fix.** Deliver the text as media, not as an effect: `openshot_captions_burn`
draws each cue to a transparent PNG sized to the project frame and places it on a
`captions` track above the video. Image clips composite normally, so the text
appears in the GUI preview, in a headless render, and in the export.

**Cost of the fix, say it out loud.** The text is baked into pixels. The GUI's
Captions panel will not list these cues, `srt_export` reports zero of them, and
changing wording means editing the sidecar and re-burning -- not typing in a box.
The tool's own sidecar convention is `_artifacts/captions/cues.json` inside
whatever project it is burning into.

## 2. OpenShot zeroes clip Alpha on load when the profile disagrees

**Symptom.** The whole preview is black for the entire timeline, every clip, at
every playhead position. Transform box visible over black picture. Export is
black too.

**Cause.** Observed: a project whose stored `width`/`height` do not match its
declared `profile` string gets rewritten by the GUI on load -- the frame size is
forced to the profile's, and clip `alpha` keyframes come back as `0.0`. A
tutorial project that had never been GUI-saved carried `alpha = 1.0`; after the
GUI opened and saved the same document, all clips read `alpha = 0.0`.

**Proof.** `scripts/inspect_project.py <file.osp>` reports each clip's alpha and
whether the declared profile matches the stored frame size.

**Fix.** Two steps, both needed:

1. Declare a profile that actually matches the frame. The install ships
   `FHD Vertical 1080p 30 fps` for 1080×1920 (`profiles\01080x1920p0030_09-16`).
   Through the MCP tools: `openshot_property_set` on path `profile`.
2. Write alpha as a **flat 1**, not a ramp: two points, both `Y = 1.0`, spread
   wide (`X = 0` and `X = 1000000`) so the value is 1 however frames are mapped.

**Do not set Alpha by typing in the Properties panel.** Doing so makes OpenShot
write a *ramp* instead -- observed as
`alpha = [(1, 0.0), (991, 0.0), (1170, 1.0)]`, i.e. invisible for most of the
clip and fading in at the very end. Worse than the original.

## 3. GUI-saved projects use relative media paths

**Symptom.** A project that looks fine in the GUI renders black, or preflight
reports `media_missing`, when driven from a script.

**Cause.** OpenShot saves reader paths relative to the `.osp`
(`..\..\..\..\..\..\Downloads\Media\file.mp4`) and its own assets as
`@transitions/common/fade.svg`. libopenshot resolves those against the
*process* working directory, not the project's.

**Fix.** Already handled in `openshot_mcp\engine.py`: `load_project()` resolves
relative paths against the project folder and `@` against the install root, and
`project_save()` writes absolute paths back out. Relevant when reading a
GUI-saved project with any other tool: resolve first.

## 4. Animated clip effects do not ramp headless

**Symptom.** A Brightness fade-to-black on the last two seconds of a clip blacks
out the *entire* clip; or a slow zoom holds still then jumps.

**Cause.** Measured across six variants (static vs ramped, hand-built vs
natively serialised keyframes, four different frame bases), reading mean luma per
sampled frame: a **static** value applies correctly (`brightness = 0` leaves the
picture alone, `-1` blacks it), but any **ramp** on a clip-level effect
collapses to the ramp's last value everywhere.

**Mask transitions are different -- they animate.** That is why the fades at
seams work, and why a fade-to-black ending is built from a black-mask transition
rather than a Brightness ramp.

**Fix for a fade-out at the end.** Place a transition whose mask is a solid black
image, with the brightness ramp **reversed** (`X=1 → Y=-1`, `X=frames → Y=1`), so
the black overlay grows across the window. Measured luma for a 1080×1920 tail:

| window | behaviour |
|---|---|
| 1.5 s, reversed | normal to 68.45, then 82 → 53 → 31 → 2 in the last 0.6 s (too quick) |
| 3.0 s, reversed | smooth dim from ~67.7, black at 69.05 (**~1.4 s of visible fade**) |
| 6.0 s, reversed | already dimming at 67.1, black by 68.9 (too slow) |

So ask for the window in terms of the *visible* ramp: a 3.0 s reversed-black-mask
window is the one that reads as a 1.5 s fade out.

## 5. The stock `fade.svg` mask dips and returns

**Symptom.** A transition intended as "fade to black" at a seam goes dark then
comes back up.

**Cause.** Measured: the mask's darkest point sits roughly 10–15 % into its
window, not at the middle or the end. A window placed symmetrically over a seam
therefore dips early and recovers over the incoming shot.

**Fix.** For a genuine dip-to-black at a seam, use the black-mask transition of
trap 4 across the seam instead of `fade.svg`; or accept `fade.svg` as what it is,
a quick cross-dip, which is what the Wimbly seams at 14.9 / 48 / 80 s use and it
reads correctly there.

## 6. Headless versus GUI, and what each can do

- **Headless cannot render captions** (trap 1). Everything else it can do, and it
  does it identically to the GUI.
- **The GUI is not a fallback for captions.** It tolerates the fault silently and
  still shows nothing.
- **libopenshot's writer faults after a handful of Timeline/Writer lifecycles in
  one process** (`0xC0000005` in `FFmpegWriter.Close()`, deterministic at the
  fourth pure render). This is why measurement renders go to
  `openshot_mcp\render_child.py`, one render per process, and why full video
  renders stay in-process only because eight consecutive x264/aac/mp4 renders were
  observed to survive.
- **`Frame.CheckPixel` gives wrong answers** on some columns of rendered frames.
  Pixel checks save PNG and read them with Pillow instead (the pattern is in
  `openshot-mcp\tools\test_fanout_pixels.py`).

## 7. Environment and process traps

- **New MCP tools need an OpenWork/OpenCode restart** to appear in a chat's tool
  list. The server process caches its tool registry; a file edit does not.
- **"Connected" on a providers page is a stored credential, not a health check.**
- **Times are seconds** everywhere in the tools; the GUI displays
  `HH:MM:SS,mmm`. Convert before comparing what the user reports against what a
  tool returns.
- **The GUI holds its own copy of the project.** If a script saves the `.osp`
  while the GUI has it open, the GUI will overwrite the file on its next save.
  Tell the person to reopen the project before looking at changes.

## 8. Render cost, for deciding whether to just render

Measured on this machine at 1080×1920, 30 fps, libx264:

| film | render time |
|---|---|
| 109.06 s (3,272 frames) | 96 s |
| 69.07 s (2,073 frames) | 69–72 s |

Roughly **1 second of render per second of timeline**, i.e. real time. So a
sub-two-minute film is safe to render without asking; a 5–10 minute timeline is
not, and should be offered as a choice rather than started silently.

For checking an edit rather than delivering it, a low-res silent preview is two
orders of magnitude cheaper: `openshot_seam_check` renders a 3 s window at 240 px
in about **3.3 s cold, 0.2 s cached**, where the same window at project size takes
about 30 s.
