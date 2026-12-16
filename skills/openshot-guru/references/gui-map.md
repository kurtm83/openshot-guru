# OpenShot 3.4 GUI map

Orientation for someone who already knows video editing but not this app. Labels
are as they appear in the installed window; the install root is resolved from
`OPENSHOT_ROOT` or the usual per-platform location (Windows:
`C:\Program Files\OpenShot Video Editor`).

## Window layout

```
menu:  File  Edit  Title  View  Help
toolbar: New Project | Open Project | Import Files | Choose Profile
         ................................  Save Project | Export Video
------------------------------------------------------------------
| Properties | Project Files      | Video Preview          | Effects |
|            |                      |                        | Captions|
------------------------------------------------------------------
| Timeline: Add Track | undo redo | snap | ... | Add Marker |  |
| 00:00:00,000   0:00  00:00:16  00:00:32  00:00:48  00:01:04   |
| Track 5  [clip][clip][clip]                                   |
| Track 4  (empty)                                              |
```

## Reading the timeline

- **Time format is `HH:MM:SS,mmm`** with a comma, not a dot. `00:00:02,16` is
  2.16 s. Major ruler ticks are every **16 seconds**, minor ticks every 4 -- so
  "about 48" is the third labelled tick.
- **Tracks** are numbered from the bottom (Track 1 lowest). A project imported
  by the MCP tools puts its clips on **Track 5**, the topmost of the five
  defaults. Higher track wins where two clips overlap.
- **The ▼ on a track header** expands it; the blue bar at the left edge is the
  track's lock/visibility handle.
- **Coloured circles on a clip are its effects**, lettered by initial: `S`
  Saturation, `B` Brightness, `C` Caption. Click the clip and the Properties
  panel lists the same effects with their fields.
- **The playhead line** is draggable anywhere in the ruler or the track area.
  Clicking empty timeline space moves it; it does not deselect a clip.
- **Snap** (magnet icon) clips drags and splits to clip edges, markers and the
  playhead. Leave it on while learning: most beginner mistakes are a clip left
  a few frames off its neighbour.

## Panels

Every panel header has two icons: a **square** (float/detach the panel into its
own window) and **✕** (close it). If a panel vanishes, restore it from
**View**. Floating the *Video Preview* panel and dragging it large is the single
most useful thing for judging text and focus -- the docked preview is only about
100 px tall, which is too small to read any caption.

### Properties

Shows the selected clip's fields. Two visual states matter:

- **Grey/white field** = one static value.
- **Blue field** = keyframed. A small keyframe toggle icon appears at the right
  of the field. Blue is normal for Location, Origin, Volume, Enable Audio/Video
  (they arrive keyframed from the importer) -- it is *not* a problem by itself.

Fields worth knowing:

| Field | Meaning |
|---|---|
| Alpha | Opacity, 0–1. **0 = the clip is invisible.** See `traps.md`. |
| Composite | Blend mode; `Normal` is what is wanted almost always. |
| Gravity | `Center`, `TopLeft`, `Fill`... where the image sits in the frame. |
| Location X/Y | Position, −1..1 as fractions of the frame. |
| Origin X/Y | Pivot for scale/rotation, 0..1 (0.5 = centre). |
| Scale | Zoom, 1 = unchanged. |
| Enable Audio / Video | `Auto` unless deliberately muted. |
| Channel Filter / Mapping | −1 = unused. Leave alone. |
| Duration / Start / End | Trim, in seconds (End is a source in-point). |

Typing into a field commits on **Enter** or **Tab**. Double-click selects the
field's contents.

### Project Files

The imported media, with `Show All | Video | Audio` tabs and a filter box.
Drag an item from here onto a track to place it. A black thumbnail here means
the file itself is black, not that the timeline is broken.

### Effects / Captions

Right-hand dock. **Effects** is a scrollable tile list -- this build ships 21
effect types. Drag a tile onto a clip to apply it. **Captions** is the panel for
`Caption` effects; on this install it is a trap (see `traps.md`) because the
effect renders nowhere.

### Video Preview

Transport row: jump to start, step back, play, step forward, jump to end. When a
clip is selected the title reads **"Video Preview (Transform)"** and a bounding
box with handles appears over the picture: drag the box to move the clip, the
corner handles to scale it. The box is drawn even when the picture under it is
black, so a visible transform box with a black image is the signature of
Alpha = 0.

## Menus

- **File** — New / Open Project / Save / Save As, Import Files, **Export Video**,
  Recent Files, Quit. `Ctrl+S` saves, `Ctrl+O` opens.
- **Edit** — Undo `Ctrl+Z`, Redo `Ctrl+Y`, Cut/Copy/Paste clip.
- **Title** — the title/template editor (separate window).
- **View** — restore panels, toggle the grid, zoom the timeline.
- **Help** — version, and the log window that shows the native errors a
  headless crash would have printed.

## Choose Profile

Opens the frame-size picker. Profiles live in the install's `profiles\` folder:
one plain `key=value` text file per profile, named for the profile (several hundred
of them on a full install), alongside `definitions\` and `legacy\` subfolders that
hold JSON and are not profiles. Each file carries `description`, `width`, `height`,
`frame_rate_num`, `sample_rate`.

Vertical footage uses `01080x1920p0030_09-16`, whose description is **"FHD Vertical
1080p 30 fps"**. The naming pattern is `WIDTHxHEIGHTpFPS_ASPECT`, so a grep over the
folder finds any size: `1080x1920` for vertical 1080, `1920x1080` for horizontal.

**Choosing a profile rescales the canvas, it does not rescale the clips.** After
switching, a project whose clips were framed for another size needs its
Gravity/Location/Scale revisited.

## Export Video

The export dialog: profile (or Custom), target file, and quality. Export runs
through the same libopenshot as the headless renderer, so anything that faults
headless can fault here too -- but the GUI tolerates more and shows a progress
window. This is the only route to captioned output while the `Caption` effect is
broken, and even then the caption effect is the thing that fails, so burned
title cards (`captions_burn` in the MCP tools) are the reliable path from either
side.

## Where to look when confused

1. **Blank preview** → select the clip, read **Alpha** in Properties.
2. **Wrong shape / bars** → **Choose Profile**, and check the project's
   `width`/`height`.
3. **Media missing** → *Project Files* thumbnail black, or the file was moved
   since the project was saved.
4. **Effect not visible** → is it on the clip (badge present) and is its window
   under the playhead? Click the clip and read the effect's Start/End.
5. **Nothing I do appears** → the preview may be showing a frame outside the
   effect window; move the playhead into it.
