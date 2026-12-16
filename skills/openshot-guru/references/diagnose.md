# Diagnosing an OpenShot project, and mapping GUI actions to the file

Two tables for reading a person's `.osp` and working out what they are looking at.
Run `scripts/inspect_project.py <file.osp>` first: it prints everything both tables
need, in one pass, with a verdict list.

## Symptom → cause → fix

| What they say | Cause | Fix |
|---|---|---|
| "The preview is just black, the whole thing" | Clip `alpha` = 0 on every clip, usually after the GUI rewrote a project whose profile disagreed with its frame size | Set the real profile, then write alpha as a flat 1 (two points, both `Y=1.0`). Never type Alpha in the Properties panel -- see `traps.md` §2 |
| "Black at the start, fine later" | A fade-in transition whose window opens on nothing, or the first clip trimmed to zero length | Check the transition's `position` against the first clip's `position`; check every clip's `end - start > 0` |
| "One clip is black but the others are fine" | That clip's source is missing, or its trim runs past the end of the media, or `Enable Video` is off | Resolve the reader path; compare `end` against the file's real duration; read `has_video` |
| "I see the little caption icon but no text" | The `Caption` effect faults in this build; the GUI swallows it | Burn the cues as transparent PNG cards (`openshot_captions_burn`). See `traps.md` §1 |
| "My caption is gone from the Captions panel" | Expected after burning to cards -- the text is pixels now, not an effect | Read the sidecar `cues.json`, not the panel |
| "The video has black bars on the sides" | Vertical clips in a landscape canvas: project `width`/`height` came from the profile, not the footage | Choose Profile → `FHD Vertical 1080p 30 fps` for 1080×1920, or fix Gravity/Scale per clip |
| "It's sideways" | Phone rotation is stored as a display matrix this reader ignores | Convert first: `openshot_media_convert` bakes the rotation into pixels and reports `baked_rotation` |
| "My fade goes dark then comes back" | The stock `fade.svg` mask's darkest point is ~10–15 % into its window | Use a reversed black-mask transition for a real dip-to-black. `traps.md` §4–5 |
| "The fade blacks out the whole clip" | Animated clip-level effects collapse to their last value in this build | Same: build the fade from a transition, not a Brightness ramp |
| "Renders fine for you but the file is black for me" | Their GUI had the project open while a script saved it, then it re-saved its stale copy | Reopen the `.osp` in the GUI before looking |
| "Nothing I click does anything" | The panel was closed, or the playhead is outside the effect/transition window | Restore from **View**; move the playhead into the window |
| "Preflight says OK but it looks wrong" | Preflight checks the file, not taste: overlaps, transitions and framing it considers legal | Sample frames instead: `openshot_seam_check` |

## GUI action → what changes in the `.osp`

Knowing this makes a saved project readable as a record of what was done, and
makes it possible to answer "what did I just change?" without guessing.

| GUI action | Document change |
|---|---|
| Drag a clip along its track | `clips[i].position` (seconds) |
| Drag a clip to another track | `clips[i].layer` (the track's `number`, e.g. 5000000) |
| Trim a clip's left edge | `clips[i].start` **and** `clips[i].position` move together |
| Trim a clip's right edge | `clips[i].end` only |
| Split (scissors) | one clip becomes two; the new one gets a fresh `id`, `position` = split time, `start` = split source time. Effects are copied, not retimed -- use `ripple_cut` instead |
| Ripple delete a stretch | `ripple_cut`: clips after slide left by the removed length, a straddling clip splits with its tail at the seam, effects/captions are refitted to the surviving piece, transitions move or shrink or drop, markers inside the range go |
| Apply an effect tile | a new entry in that clip's `effects[]`, with `type`, `id`, `position`/`start`/`end` relative to the clip |
| Keyframe a Properties field | that field becomes `{"Points": [...]}`; the field turns blue. Frame numbers in `co.X` are **1-based** |
| Add a transition (drag between clips) | an entry in the **top-level** `effects[]` of `type: "Mask"`, with a `reader` pointing at the mask image, `position`, and a `brightness` ramp 1.0 → −1.0 plus `contrast` 3.0 |
| Add a marker | `markers[]` with `id`, `position`, `name` |
| Change volume slider | the clip's `volume` keyframe (linear gain, 1.0 = unchanged) |
| Choose Profile | `profile` string **and** `width`/`height` -- and possibly every clip's `alpha` (trap §2) |
| Save | rewrites reader paths as relative to the `.osp` (trap §3) |
| Import a file | appends to `files[]` with the probe result (duration, codecs, size) |

## Frame-number note

Effect keyframe `X` values are frames, 1-based, at the project's fps. For a clip
effect, the axis this build actually evaluates is not stable across shapes, so
prefer a static value or a transition ramp. For a transition, the ramp is
`1 → duration_in_frames + 1`: `_transition_brightness` writes
`AddPoint(1, 1.0)` and `AddPoint(round(duration * fps) + 1, -1.0)`.

Conversions worth having ready: at 30 fps, 1 s = 30 frames, 1.5 s = 45, 3 s = 90.
So a 3 s fade-out window is `X = 1 → 91`.
