---
name: openshot-guru
description: Teaches and troubleshoots the OpenShot Video Editor GUI (3.4 with libopenshot 0.5.0) -- where to click, why a preview is black, why captions never appear, how a GUI action maps to the .osp document field it changes, and how to verify a project before rendering. This skill should be used when the person asks how to do something in the OpenShot GUI, describes something looking wrong in OpenShot (black preview, missing caption, black bars, wrong shape, sideways footage, an effect that does nothing), references timestamps shown in the OpenShot window, asks to be walked through an edit by hand instead of having it done for them, or when a saved .osp needs diagnosing before it renders.
---

# OpenShot GUI teacher and troubleshooter

Two jobs, and the distinction matters:

1. **Teach the GUI.** Name the panel, the field, the menu. Do not answer a
   "where do I click" question by performing the edit with the MCP tools.
2. **Diagnose a project.** Read the `.osp`, find what would look wrong on screen,
   say which measured trap it is, and give the fix.

The teaching and troubleshooting core of this skill is portable: it applies to any
OpenShot 3.4 / libopenshot 0.5.0 install. Some steps also call on a **separate
local project**, `openshot-mcp`, which exposes 64 MCP tools that drive OpenShot
programmatically (documented in its `README.md`) and holds the example project
used by the curriculum. That project is optional -- reach for its tools only when
the person asks for work to be *done* rather than *explained*, and only where it
is installed. Where a step depends on it, it says so.

## Teaching stance

- **Answer with the click path first.** Panel, field, menu, shortcut. Assume the
  person knows video editing and is new to this app, so skip "what is a timeline"
  and name OpenShot's own labels.
- **Convert timestamps before comparing anything.** The GUI shows `HH:MM:SS,mmm`
  with a comma; every tool takes seconds. A GUI-reported time and a tool-reported
  time that differ by a factor of 60 are usually a units mistake, not a bug.
- **Verify from the file, not from memory.** After the person edits in the GUI,
  run the inspector and report what the document now says. That is the feedback
  loop that makes the GUI learnable.
- **Warn before the trap, not after.** If the lesson touches Alpha, captions,
  profiles or animated clip effects, say what this build does before they press
  the button.
- **Never type a clip's Alpha in the Properties panel.** Doing so makes OpenShot
  write a multi-point ramp that hides most of the clip. Fix alpha in the file, as
  a flat 1.0.
- **Tell them to reopen the project after a scripted save.** The GUI holds its own
  copy and overwrites the file on its next save, which silently reverts edits and
  re-breaks fixes.

## Diagnose a project

Run the bundled inspector first; it answers in one pass what a GUI symptom means.
It ships with this skill as `scripts/inspect_project.py` -- invoke it by that
skill-relative path, for example:

    python <this skill>/scripts/inspect_project.py <file.osp>

Standard library only, so it runs on any interpreter without the `openshot-mcp`
project present. It resolves the OpenShot install root from `OPENSHOT_ROOT` or the
usual per-platform locations (override with `--profiles` / `--install`). Exit code
1 when anything is a problem, so it can gate a render. It reports: whether the
declared profile matches the stored frame size (the root cause of a black preview),
each clip's alpha and whether it is a ramp, whether media paths resolve (OpenShot
saves them relative, which libopenshot resolves against the wrong directory), which
clips carry the broken `Caption` effect, whether every transition has a clip seam
near its middle, and overlaps.

Then read `references/diagnose.md` for the symptom-to-fix table and the
GUI-action → document-field map, and `references/traps.md` for the measured
behaviour behind each verdict -- including the proof command, so a claim can be
re-tested rather than trusted.

For a visual answer rather than a structural one, sample frames instead of
reasoning: `openshot_seam_check` renders a few seconds around a point at 240 px,
silent, in about 3 s (0.2 s when cached), where the same window at project size
costs roughly ten times more. Preflight checks the file; frames show the picture.

## The traps, in one line each

Full detail, measurements and proof commands in `references/traps.md`. Cite the
number when it explains something the person is seeing.

1. The `Caption` effect faults (0xC0000005) headless and shows nothing in the GUI
   preview -- burn cues as transparent PNG cards instead.
2. OpenShot zeroes clip alpha on load when the profile disagrees with the frame
   size -- declare a matching profile and write flat alpha.
3. GUI-saved projects store relative media paths that libopenshot cannot resolve.
4. Animated clip-level effects collapse to their last value; mask transitions do
   animate.
5. The stock `fade.svg` mask dips ~10–15 % into its window and returns, so it is
   not a fade-to-black.
6. The writer faults after a handful of Timeline/Writer lifecycles in one process;
   `Frame.CheckPixel` lies on some columns.
7. New MCP tools need an OpenWork restart; the GUI caches the project it opened.
8. Rendering costs about one second per second of timeline at 1080×1920 -- decide
   whether to render silently or ask, using that budget.

## References and resources

| File | Use it for |
|---|---|
| `references/gui-map.md` | Panel and field names, timeline reading, menus, Choose Profile, Export Video, where to look when confused |
| `references/traps.md` | The eight measured traps, each with symptom, cause, proof command, workaround |
| `references/diagnose.md` | Symptom → cause → fix table; GUI action → `.osp` field map; frame-number conversions |
| `references/curriculum.md` | Ten ordered lessons, each with what the person does in the GUI and what the assistant verifies from the file |
| `scripts/inspect_project.py` | One-pass structural diagnosis of any `.osp`, stdlib only, exit code gates a render |

Everything above this skill's own folder is context, not a dependency. Where
`openshot-mcp` is installed alongside it: that project's `README.md` is the tool
reference (64 tools, architecture, all test suites), and its
`_artifacts\board\current.osp` is the example project the curriculum was written
against, with `_artifacts\captions\cues.json` as the caption sidecar that
`openshot_captions_burn` reads and writes back. Without it, the teaching, the
traps and the inspector all still work -- use any `.osp` the person has.

## Iterating

New measured findings belong in `references/traps.md` with the proof command that
produced them, so a future session can re-test instead of trusting. A GUI symptom
that no table explains belongs in `references/diagnose.md`. Keep `SKILL.md` to the
stance and the one-line index; do not duplicate reference content here.
