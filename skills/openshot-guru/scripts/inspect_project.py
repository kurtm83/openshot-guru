#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read an OpenShot .osp and report the things that make it look wrong.

    python scripts/inspect_project.py <file.osp> [--profiles DIR] [--json]

Standard library only, so it runs on any interpreter (3.13 on this workspace).
It answers the questions a GUI symptom raises -- is the media reachable, is any
clip transparent, does the declared profile match the frame, does every
transition have a seam to blend -- without opening the app and without
importing libopenshot.

Exit code is 1 when any verdict is a problem, 0 when the file is sound, so it
can gate a render in a script.
"""
import argparse
import json
import os
import sys

# OpenShot's install root is resolved, not hard-coded, so the same skill runs on
# a Windows, Linux or macOS box. Order: the OPENSHOT_ROOT environment variable
# (the one the openshot-mcp engine already uses), then the usual per-platform
# locations, then anything on the way that has a ``profiles`` subfolder.
PLATFORM_INSTALLS = (
    r"C:\Program Files\OpenShot Video Editor",
    r"C:\Program Files (x86)\OpenShot Video Editor",
    "/usr/share/openshot-qt",
    "/opt/OpenShot Video Editor",
    "/Applications/OpenShot Video Editor.app/Contents/Resources",
    os.path.expanduser("~/openshot-qt"),
)


def default_install_root():
    override = os.environ.get("OPENSHOT_ROOT")
    candidates = ([override] if override else []) + list(PLATFORM_INSTALLS)
    for root in candidates:
        if root and os.path.isdir(os.path.join(root, "profiles")):
            return root
    # Nothing with a profiles folder: fall back to the first existing candidate
    # so the caller still gets a usable path to report.
    for root in candidates:
        if root and os.path.isdir(root):
            return root
    return candidates[0] if candidates else None


def default_profiles_dir():
    root = default_install_root()
    return os.path.join(root, "profiles") if root else None


def profile_sizes(directory):
    """Map profile description -> (width, height, fps) from the install.

    OpenShot stores one plain key=value file per profile, named for the profile
    and sitting directly in the profiles folder (alongside ``definitions`` and
    ``legacy`` subfolders, which hold JSON and are not profiles). Walk and parse
    anything that looks like a profile file rather than assuming a depth.
    """
    table = {}
    if not directory or not os.path.isdir(directory):
        return table
    for dirpath, _dirs, files in os.walk(directory):
        for name in files:
            entry = os.path.join(dirpath, name)
            fields = {}
            try:
                with open(entry, "r", encoding="utf-8",
                          errors="replace") as handle:
                    for line in handle:
                        if "=" in line:
                            key, value = line.strip().split("=", 1)
                            fields[key.strip()] = value.strip()
            except OSError:
                continue
            description = fields.get("description")
            if not description or "width" not in fields:
                continue
            try:
                width = int(fields["width"])
                height = int(fields["height"])
            except (KeyError, ValueError):
                continue
            fps = (int(fields.get("frame_rate_num", 30)),
                   int(fields.get("frame_rate_den", 1) or 1))
            table[description] = (width, height, fps)
    return table


def kf_value(field, default=None):
    """First Y of a keyframe field, or the plain scalar, or default."""
    if isinstance(field, dict):
        points = field.get("Points") or []
        if points:
            try:
                return float(points[0].get("co", {}).get("Y", default))
            except (TypeError, ValueError):
                return default
        return default
    if isinstance(field, (int, float)):
        return float(field)
    return default


def resolve(path, base, install=None):
    """Where a stored reader path actually lands, and whether it exists."""
    if not path:
        return None, "no path"
    if path.startswith("@"):
        root = install or (os.path.dirname(base) if base else None)
        if not root or not os.path.isdir(root):
            return path, "install asset (%s, install root unknown)" % path
        joined = os.path.normpath(os.path.join(root, path[1:].replace("/", os.sep)))
        return joined, ("found (install asset)" if os.path.isfile(joined)
                        else "MISSING (install asset)")
    if os.path.isabs(path):
        return path, "found" if os.path.isfile(path) else "MISSING"
    joined = os.path.normpath(os.path.join(base, path))
    return joined, "found (relative)" if os.path.isfile(joined) else "MISSING (relative)"


def clip_span(clip):
    return float(clip.get("end", 0)) - float(clip.get("start", 0))


def inspect(path, profiles_dir, install_dir=None):
    base = os.path.dirname(os.path.abspath(path))
    install = install_dir or (os.path.dirname(profiles_dir) if profiles_dir else None)
    with open(path, "r", encoding="utf-8") as handle:
        doc = json.load(handle)

    width = int(doc.get("width") or 0)
    height = int(doc.get("height") or 0)
    fps_raw = doc.get("fps") or {}
    fps = (int(fps_raw.get("num", 30)), int(fps_raw.get("den", 1) or 1))
    fps_value = fps[0] / float(fps[1] or 1)

    clips = sorted(doc.get("clips", []), key=lambda c: float(c.get("position", 0)))
    transitions = doc.get("effects", []) or []
    markers = doc.get("markers", []) or []

    report = {
        "file": os.path.abspath(path),
        "declared_profile": doc.get("profile"),
        "frame": "%dx%d" % (width, height),
        "fps": "%d/%d (%.3f)" % (fps[0], fps[1], fps_value),
        "timeline_seconds": 0.0,
        "clips": [],
        "transitions": [],
        "markers": [{"position": round(float(m.get("position", 0)), 3),
                     "name": m.get("name", "")} for m in markers],
        "verdicts": [],
    }

    problem = False

    def verdict(level, message):
        nonlocal problem
        if level == "error":
            problem = True
        report["verdicts"].append({"level": level, "message": message})

    sizes = profile_sizes(profiles_dir)
    declared = report["declared_profile"]
    if declared in sizes:
        want_w, want_h, want_fps = sizes[declared]
        if (want_w, want_h) != (width, height):
            verdict("error", "profile %r is %dx%d but the project stores %dx%d -- "
                             "OpenShot rewrites the frame on load and, with it, "
                             "clip alpha. Set the profile that matches, or the "
                             "size that matches the profile."
                    % (declared, want_w, want_h, width, height))
        if want_fps != fps:
            verdict("warning", "profile %r is %d/%d fps but the project stores "
                               "%d/%d." % (declared, want_fps[0], want_fps[1],
                                           fps[0], fps[1]))
    elif declared:
        verdict("info", "profile %r is not in %s (custom, or the profiles "
                        "folder was not readable)." % (declared, profiles_dir))

    ends = []
    for clip in clips:
        alpha = kf_value(clip.get("alpha"), 1.0)
        alpha_points = (clip.get("alpha") or {}).get("Points") or []
        has_video = kf_value(clip.get("has_video"), None)
        resolved, status = resolve((clip.get("reader") or {}).get("path"),
                                   base, install)
        span = clip_span(clip)
        position = float(clip.get("position", 0))
        ends.append(position + max(span, 0.0))
        entry = {
            "id": clip.get("id"),
            "track": clip.get("layer"),
            "position": round(position, 3),
            "length": round(span, 3),
            "source": "%s -> %s" % (round(float(clip.get("start", 0)), 3),
                                    round(float(clip.get("end", 0)), 3)),
            "media": status,
            "path": resolved or (clip.get("reader") or {}).get("path"),
            "alpha": alpha,
            "alpha_points": len(alpha_points),
            "effects": [e.get("type") for e in clip.get("effects", []) or []],
        }
        report["clips"].append(entry)

        if status.startswith("MISSING") or status == "no path":
            verdict("error", "clip %s: media %s (%s)"
                    % (clip.get("id"), status, entry["path"]))
        elif status == "found (relative)":
            verdict("warning", "clip %s: media stored as a relative path, which "
                               "libopenshot resolves against the process working "
                               "directory, not the project. Resolve before any "
                               "scripted render." % clip.get("id"))
        if span <= 0:
            verdict("error", "clip %s has no length." % clip.get("id"))
        if alpha is not None and alpha <= 0.001:
            verdict("error", "clip %s has alpha %.3f -- it is invisible. This is "
                             "why the preview is black. Write a flat 1.0 (two "
                             "points, both Y=1.0); do not type it in the GUI."
                    % (clip.get("id"), alpha))
        elif len(alpha_points) > 2:
            verdict("warning", "clip %s has a %d-point alpha ramp; a ramp written "
                               "by the GUI can hide most of the clip."
                    % (clip.get("id"), len(alpha_points)))
        if has_video is not None and has_video == 0:
            verdict("warning", "clip %s has Enable Video off (has_video=0); "
                               "-1 is Auto and is normal." % clip.get("id"))
        if any(e.get("type") == "Caption" for e in clip.get("effects", []) or []):
            verdict("error", "clip %s carries a Caption effect: this libopenshot "
                             "build faults on it (0xC0000005) headless, and the GUI "
                             "preview shows no text. Burn the cue as a PNG card "
                             "instead -- openshot_captions_burn." % clip.get("id"))
        if width % 2 or height % 2:
            verdict("error", "frame %dx%d has an odd side; h.264 rejects it."
                    % (width, height))

    report["timeline_seconds"] = round(max(ends) if ends else 0.0, 3)
    if not clips:
        verdict("error", "the timeline has no clips.")
    elif report["timeline_seconds"] <= 0:
        verdict("error", "the timeline has no duration.")

    by_track = {}
    for clip in clips:
        by_track.setdefault(clip.get("layer"), []).append(clip)
    for layer, track_clips in by_track.items():
        ordered = sorted(track_clips, key=lambda c: float(c.get("position", 0)))
        for earlier, later in zip(ordered, ordered[1:]):
            if float(earlier.get("position", 0)) + clip_span(earlier) \
                    > float(later.get("position", 0)) + 1e-3:
                verdict("warning", "clips %s and %s overlap on track %s; the "
                                   "higher one hides the other."
                        % (earlier.get("id"), later.get("id"), layer))

    for entry in transitions:
        position = float(entry.get("position", 0))
        window = float(entry.get("end", 0)) - float(entry.get("start", 0))
        mask = (entry.get("reader") or {}).get("path")
        _, mask_status = resolve(mask, base, install)
        mid = position + window / 2.0
        boundaries = sorted(set(
            round(float(c.get("position", 0)) + max(clip_span(c), 0.0), 4)
            for c in clips))
        nearest = min(boundaries, key=lambda b: abs(b - mid)) if boundaries else None
        seam_ok = nearest is not None and abs(nearest - mid) <= window
        report["transitions"].append({
            "id": entry.get("id"),
            "type": entry.get("type"),
            "position": round(position, 3),
            "window": round(window, 3),
            "mask": os.path.basename(mask or "") or None,
            "mask_status": mask_status,
            "seam_near": round(nearest, 3) if seam_ok else None,
            "brightness": [(kf_value(entry.get("brightness")))],
        })
        if mask_status.startswith("MISSING") or mask_status == "no path":
            verdict("error", "transition %s: mask %s" % (entry.get("id"),
                                                         mask_status))
        elif mask_status == "found (relative)":
            verdict("warning", "transition %s: mask stored relative."
                    % entry.get("id"))
        if window <= 0:
            verdict("error", "transition %s has a zero-length window."
                    % entry.get("id"))
        elif not seam_ok:
            verdict("warning", "transition %s at %.3f s has no clip seam near its "
                               "middle (nearest %.3f s) -- it will blend a clip "
                               "with whatever is behind it."
                    % (entry.get("id"), position,
                       nearest if nearest is not None else 0.0))

    return report, problem


def print_report(report):
    print("file      %s" % report["file"])
    print("profile   %r   frame %s   fps %s"
          % (report["declared_profile"], report["frame"], report["fps"]))
    print("timeline  %.3f s   %d clip(s), %d transition(s), %d marker(s)"
          % (report["timeline_seconds"], len(report["clips"]),
             len(report["transitions"]), len(report["markers"])))
    print()
    print("clips")
    for clip in report["clips"]:
        print("  %-11s track %-8s pos %8.3f  len %7.3f  src %-18s  alpha %-5s "
              "(%d pt)  %s  %s"
              % (clip["id"], clip["track"], clip["position"], clip["length"],
                 clip["source"], clip["alpha"], clip["alpha_points"],
                 clip["media"], ",".join(clip["effects"]) or "no effects"))
    if report["transitions"]:
        print()
        print("transitions")
        for entry in report["transitions"]:
            print("  %-11s %-6s pos %8.3f  window %5.3f  mask %-18s %-16s  seam %s"
                  % (entry["id"], entry["type"], entry["position"], entry["window"],
                     entry["mask"], entry["mask_status"],
                     ("%.3f" % entry["seam_near"]) if entry["seam_near"]
                     else "none near middle"))
    if report["markers"]:
        print()
        print("markers   " + "  ".join("%.3f:%s" % (m["position"], m["name"] or "-")
                                       for m in report["markers"]))
    print()
    if not report["verdicts"]:
        print("verdict   sound -- nothing here would look wrong in the GUI")
        return
    print("verdicts")
    glyph = {"error": "PROBLEM", "warning": "check ", "info": "note  "}
    for item in report["verdicts"]:
        print("  %s %s" % (glyph.get(item["level"], item["level"]), item["message"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project")
    parser.add_argument("--profiles", default=default_profiles_dir(),
                        help="OpenShot profiles folder (default: resolved from "
                             "OPENSHOT_ROOT or the usual install paths)")
    parser.add_argument("--install", default=None,
                        help="OpenShot install root, for @-prefixed asset paths "
                             "(default: the parent of --profiles)")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    if not os.path.isfile(args.project):
        print("no such project: %s" % args.project, file=sys.stderr)
        return 2
    try:
        with open(args.project, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
    except ValueError as exc:
        print("not readable JSON (a .osp is plain text): %s" % exc, file=sys.stderr)
        return 2
    if not isinstance(doc, dict) or "clips" not in doc:
        print("does not look like an OpenShot project (no 'clips')", file=sys.stderr)
        return 2

    report, problem = inspect(args.project, args.profiles, args.install)
    if args.as_json:
        print(json.dumps(report, indent=1))
    else:
        print_report(report)
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main())
