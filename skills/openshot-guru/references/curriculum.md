# Learning path for the OpenShot GUI

Built for someone who already knows video editing and needs OpenShot's specifics.
Ordered so each lesson uses the project from the one before. The point of every
lesson is to do it **in the GUI by hand**; the assistant's job is to set it up,
then verify what was produced from the file -- not to do it instead.

Use whatever project the person is working on. The lessons below were written
against one specific edit -- a 69.1 s vertical cat video with three clips, four
burned caption cards, fades at 6 and 39.1 s and a fade-to-black ending -- kept
here as the reference so the expected answers are concrete. Where that project is
installed (`openshot-mcp\_artifacts\board\current.osp`, with an untouched reference
copy at `openshot-mcp\_artifacts\tutorial\wimbley.osp`), the numbers match exactly;
otherwise read the times off the person's own timeline and substitute.

Before starting any lesson, run the bundled inspector on the project:

    python <this skill>/scripts/inspect_project.py <file.osp>

If it reports problems, fix those first -- they are the reason the GUI will not
behave as the lesson expects.

## 1. Read the timeline without cutting

Open the project. Move the playhead by clicking the ruler. Find: the total
duration; where each clip starts and ends; which clip is under 8 s; what the
effect badges on clip 1 are. Then ask the assistant to check the answers against
the file.

**Learned:** the `HH:MM:SS,mmm` display, 16-second major ruler ticks, track
numbering from the bottom, effect badges.

## 2. Float the preview and judge a frame

Detach the *Video Preview* panel (square icon in its header) and make it large.
Park the playhead at 2 s and read the burned caption. Then at 6.5 s and watch
what the fade actually does.

**Learned:** panel floating, why the docked preview is too small to judge text,
and what `fade.svg` looks like in motion (it dips and returns).

## 3. Trim by hand

Shorten clip 2's right edge by about 3 s using the clip handle. Do not save. Ask
the assistant to report what changed in the document, then undo in the GUI.

**Learned:** left-edge trims move `position` as well as `start`; right-edge trims
change `end` only; the GUI holds its own copy until you save.

## 4. Split, and see what splitting costs

Split clip 3 at 50 s with the scissors. Ask the assistant to compare the two
halves' effects with the original clip's.

**Learned:** `clip_split` copies effects to both halves without retiming them --
which is why the tools offer `ripple_cut` instead. This is the lesson that makes
the atomic operation make sense.

## 5. Keyframe one property

Select clip 1, open its Brightness effect, and animate `brightness` with the
keyframe editor: a value at the start and a different one at the end. Save. Then
ask the assistant to render 3 s at that point and report the mean luma per frame.

**Learned:** the blue field means keyframed; keyframe `X` is 1-based frames at the
project fps; and **this build collapses animated clip effects** -- the render will
show the clip uniformly at the ramp's last value, not a ramp. That is the single
most surprising fact about this install.

## 6. Build a real fade-out

Having learned 5, get a fade-to-black at the end properly: ask the assistant for a
reversed black-mask transition, then in the GUI change its window length and watch
the preview. Compare 1.5 s, 3 s and 6 s windows.

**Learned:** transitions animate where clip effects do not; and the visible ramp
length is not the window length (a 3 s window reads as ~1.4 s of dimming).

## 7. Captions, honestly

Add a `Caption` effect from the Effects tile in the GUI. Watch nothing appear.
Then ask the assistant to burn the same text as a card and re-open the project.

**Learned:** the effect faults in this build, the GUI swallows the fault, and the
card route is the only one that renders -- at the cost of the Captions panel and
`srt_export` no longer seeing the cue.

## 8. Profiles and shape

Note the profile in the title bar. Then use **Choose Profile** to switch to
`HD 720p 30 fps`, and look at what happens to the picture and to the clips' Alpha.
Save to a *scratch* path (never over the project you are learning on), and have the
assistant run the inspector on it to show the damage in the file.

**Learned:** choosing a profile rescales the canvas and not the clips; and this is
exactly how a project ends up with a black preview.

## 9. Export, and compare

Export from the GUI to a scratch file. Ask the assistant to sample frames from it
and from the headless render of the same project, and report whether they agree.

**Learned:** the GUI and the CLI use the same engine, so output should match --
except where the GUI silently tolerates a fault.

## 10. Audio

Find the clip's Volume field (blue = keyframed), mute one clip, and ask the
assistant to measure how loud it now plays. Compare with the GUI's own volume
slider.

**Learned:** volume is a linear multiplier where 1.0 is unchanged; measured on the
timeline, so channel mixing counts -- a mono file in a stereo project is 3 dB
quieter than the source.

## How to use the assistant alongside

- Ask **"where do I click for X"** and expect a named panel and field, not a
  tool call.
- Ask **"did I do that right?"** after a GUI edit; the inspector and the frame
  sampler answer from the file.
- Ask **"why does this look wrong"** and get the symptom table in `diagnose.md`.
- Say **"do it for me"** when you would rather not; that is the MCP route, and the
  README documents all 64 tools.
- Quote GUI timestamps freely -- they are converted to seconds before anything is
  compared.
