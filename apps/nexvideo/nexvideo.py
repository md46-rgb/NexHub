#!/usr/bin/env python3
"""NexVideo: build an exact video from a written plan.

Part of NexHub. It invents nothing. You write down the scenes, and it draws
exactly those scenes, in that order, with those words. Give it the same plan
twice and you get the same video twice.

That is the point: an AI can be told "make this video", write the plan, and
the result is what was asked for, not what a model felt like producing.

Commands:
  nexvideo spec                      print the plan format, with an example
  nexvideo make plan.json --out video.mp4
  nexvideo check                     say what is installed and what is missing

Needs ffmpeg, and Pillow (pip install pillow). Voice-over needs nexvoice.
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

VERSION = "0.1.0"
SYSTEM = {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")
HERE = Path(__file__).resolve().parent

SHAPES = {"portrait": (1080, 1920), "landscape": (1920, 1080), "square": (1080, 1080)}

# Fonts that cover Bangla as well as English, best first.
FONT_NAMES = ["NotoSansBengali-Bold.ttf", "NotoSansBengali-Regular.ttf", "Nirmala.ttf", "NirmalaB.ttf",
              "Vrinda.ttf", "kalpurush.ttf", "SolaimanLipi.ttf",
              "NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
              "Arial.ttf", "arialbd.ttf", "Helvetica.ttc", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
FONT_FOLDERS = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"),
                "C:/Windows/Fonts", "/System/Library/Fonts", "/Library/Fonts",
                str(Path.home() / "Library/Fonts")]


class VideoError(Exception):
    """Something went wrong in a way worth explaining to a person."""


# ---------- the plan format ----------

SPEC_HELP = {
    "shape": "portrait, landscape or square. Default portrait. Or give width and height instead.",
    "width": "Frame width in pixels. Only if you are not using shape.",
    "height": "Frame height in pixels. Only if you are not using shape.",
    "fps": "Frames per second. Default 30.",
    "background": "Background colour for every scene, such as #0f1b2a. Default #11161f.",
    "colour": "Text colour for every scene, such as #ffffff. Default #ffffff.",
    "font": "Full path to a .ttf font file. Leave it out and a font that covers your language is found.",
    "voice": "Settings for the spoken words: {name, language, engine, rate}. Only needed if a scene has 'say'.",
    "music": "Path to a music file played under the whole video.",
    "music_volume": "How loud the music is next to the voice, 0 to 1. Default 0.18.",
    "scenes": "The list of scenes, in order. Each one is described below.",
}

SCENE_HELP = {
    "text": "The words shown on screen. Use \\n for a line break. Leave it out for a picture with no words.",
    "say": "The words spoken aloud over this scene. Leave it out for silence.",
    "seconds": "How long the scene lasts. Leave it out and spoken words decide, or 4 seconds if silent.",
    "image": "Path to a picture to show. It is fitted inside the frame, never stretched or cropped.",
    "background": "Background colour for this scene only.",
    "colour": "Text colour for this scene only.",
    "size": "Text size in pixels. Leave it out and the text is fitted to the frame.",
    "align": "left, center or right. Default center.",
    "position": "top, center or bottom. Default center, or bottom when there is a picture.",
    "fade": "Seconds of fade in and out. Default 0.3. Use 0 for a hard cut.",
}

EXAMPLE = {
    "shape": "portrait",
    "background": "#0f1b2a",
    "colour": "#ffffff",
    "voice": {"language": "bn"},
    "scenes": [
        {"text": "NexHub", "say": "নেক্সহাব।", "seconds": 3},
        {"text": "তেরোটি ডেভেলপার টুল\nএকটি কমান্ডে", "say": "তেরোটি ডেভেলপার টুল, একটি কমান্ডে।"},
        {"image": "screenshot.png", "text": "nexhub doctor", "position": "bottom", "seconds": 5},
        {"text": "ফ্রি, ওপেন সোর্স", "say": "ফ্রি এবং ওপেন সোর্স।", "fade": 0.5},
    ],
}


def spec_text():
    lines = ["NexVideo plan format", "=" * 20, "",
             "A plan is one JSON object. Every setting below is optional except 'scenes'.", ""]
    for key, help_text in SPEC_HELP.items():
        lines.append("  %-14s %s" % (key, help_text))
    lines += ["", "Each scene in 'scenes' is an object:", ""]
    for key, help_text in SCENE_HELP.items():
        lines.append("  %-14s %s" % (key, help_text))
    lines += ["", "Rules it always follows:",
              "  - Scenes play in the order you wrote them. Nothing is added, reordered or invented.",
              "  - The words on screen are exactly the 'text' you gave, character for character.",
              "  - The words spoken are exactly the 'say' you gave.",
              "  - A scene with spoken words lasts as long as they take, plus a short breath.",
              "  - The same plan always makes the same video.", "",
              "Example:", "", json.dumps(EXAMPLE, ensure_ascii=False, indent=2)]
    return "\n".join(lines)


# ---------- helpers ----------

def need_ffmpeg():
    if not shutil.which("ffmpeg"):
        raise VideoError(
            "ffmpeg is missing, and the video cannot be put together without it.\n"
            + {"windows": "Install it with:  winget install Gyan.FFmpeg\nThen open a new terminal.",
               "macos": "Install it with:  brew install ffmpeg",
               "linux": "Install it with:  sudo apt install ffmpeg"}[SYSTEM])


def need_pillow():
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        raise VideoError("Pillow is missing, and the scenes cannot be drawn without it.\n"
                         "Install it with:  pip install pillow")


def missing_glyphs(font_path, text):
    """Which letters of `text` this font cannot draw.

    A font asked for a letter it does not have draws the same empty box every
    time. So the box is drawn once, from a code point no font fills in, and any
    letter that comes out looking exactly like it is missing.
    """
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype(font_path, 48)
    except Exception:
        return set()

    def drawn(letter):
        sheet = Image.new("L", (96, 96), 0)
        ImageDraw.Draw(sheet).text((8, 8), letter, font=font, fill=255)
        return sheet.tobytes()

    try:
        empty_box = drawn("\ue000")
    except Exception:
        return set()
    missing = set()
    for letter in set(text):
        if letter.isspace() or ord(letter) < 128:
            continue
        try:
            if drawn(letter) == empty_box:
                missing.add(letter)
        except Exception:
            missing.add(letter)
    return missing


def find_font(given=None, text=""):
    """Find a font file that can actually draw this text."""
    if given:
        path = Path(given).expanduser()
        if not path.exists():
            raise VideoError("That font file does not exist: %s" % path)
        missing = missing_glyphs(str(path), text)
        if missing:
            raise VideoError("That font cannot draw these letters: %s\n"
                             "Choose a font that covers your language." % "".join(sorted(missing))[:40])
        return str(path)

    found_any = []
    for name in FONT_NAMES:
        for folder in FONT_FOLDERS:
            root = Path(folder)
            if not root.exists():
                continue
            for found in root.rglob(name):
                found_any.append(str(found))
                if not missing_glyphs(str(found), text):
                    return str(found)
    if not found_any:
        raise VideoError("No font file was found on this computer. Give one in the plan, for example:\n"
                         '  "font": "C:/Windows/Fonts/Nirmala.ttf"')
    missing = missing_glyphs(found_any[0], text)
    raise VideoError(
        "No font on this computer can draw these letters: %s\n"
        "Without one the words would come out as empty boxes, so nothing was made.\n"
        "%s\nOr give a font that covers your language in the plan, for example:\n"
        '  "font": "C:/Windows/Fonts/Nirmala.ttf"'
        % ("".join(sorted(missing))[:40],
           {"windows": "Windows usually has Nirmala UI for Bangla and Indian languages.",
            "macos": "On macOS, install a Noto font for your language.",
            "linux": "Install one with:  sudo apt install fonts-noto"}[SYSTEM]))


def colour_of(value, fallback):
    value = (value or fallback or "").strip()
    if not value:
        raise VideoError("A colour is missing.")
    return value


def seconds_of(path):
    if not shutil.which("ffprobe"):
        return None
    done = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                           "-of", "default=nw=1:nk=1", str(path)], stdout=subprocess.PIPE, timeout=120)
    try:
        return float(done.stdout.decode().strip())
    except ValueError:
        return None


def ffmpeg(args, what):
    done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=1800)
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", "replace").strip()[-400:]
        raise VideoError("Could not %s. ffmpeg said:\n%s" % (what, detail or "nothing"))


# ---------- drawing one scene ----------

def wrap_to_width(draw, words, font, limit, split_words=False):
    """Break text into lines that fit inside `limit` pixels.

    Normally whole words are kept whole, even when one is wider than the frame:
    the caller then picks a smaller size. Only when nothing fits, split_words
    lets a very long word be cut, so the frame never overflows.
    """
    lines = []
    for paragraph in words.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        current = ""
        for word in paragraph.split(" "):
            while split_words and len(word) > 1 and draw.textlength(word, font=font) > limit:
                cut = len(word)
                while cut > 1 and draw.textlength(word[:cut], font=font) > limit:
                    cut -= 1
                if current:
                    lines.append(current)
                    current = ""
                lines.append(word[:cut])
                word = word[cut:]
            attempt = (current + " " + word).strip()
            if draw.textlength(attempt, font=font) <= limit or not current:
                current = attempt
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def draw_scene(scene, plan, font_path, size, out):
    from PIL import Image, ImageDraw, ImageFont

    width, height = size
    background = colour_of(scene.get("background"), plan.get("background") or "#11161f")
    text_colour = colour_of(scene.get("colour"), plan.get("colour") or "#ffffff")
    frame = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(frame)
    margin = int(width * 0.08)

    picture = scene.get("image")
    text_top, text_bottom = margin, height - margin
    if picture:
        path = Path(picture).expanduser()
        if not path.exists():
            raise VideoError("This picture is in the plan but not on disk: %s" % path)
        try:
            art = Image.open(path).convert("RGB")
        except Exception as error:
            raise VideoError("Could not open the picture %s (%s)." % (path, error))
        room_height = int(height * (0.62 if scene.get("text") else 0.84))
        room_width = width - 2 * margin
        scale = min(room_width / art.width, room_height / art.height)
        art = art.resize((max(1, int(art.width * scale)), max(1, int(art.height * scale))), Image.LANCZOS)
        top = margin if scene.get("text") and scene.get("position", "bottom") == "bottom" else (height - art.height) // 2
        frame.paste(art, ((width - art.width) // 2, top))
        if scene.get("text"):
            text_top = top + art.height + int(height * 0.03)

    words = scene.get("text")
    if words:
        room_width = width - 2 * margin
        room_height = text_bottom - text_top
        wanted = scene.get("size")
        chosen, lines = None, []
        sizes = [int(wanted)] if wanted else list(range(int(height * 0.10), 17, -2))
        for trial in sizes:
            font = ImageFont.truetype(font_path, trial)
            lines = wrap_to_width(draw, words, font, room_width)
            spacing = int(trial * 0.28)
            block = len(lines) * trial + max(0, len(lines) - 1) * spacing
            widest = max((draw.textlength(line, font=font) for line in lines), default=0)
            if (block <= room_height and widest <= room_width) or wanted:
                chosen = (font, trial, spacing, block)
                break
        if not chosen:  # nothing fits whole, so the smallest size may cut a word
            font = ImageFont.truetype(font_path, 18)
            lines = wrap_to_width(draw, words, font, room_width, split_words=True)
            chosen = (font, 18, 5, len(lines) * 23)
        font, trial, spacing, block = chosen

        place = scene.get("position") or ("bottom" if picture else "center")
        if place == "top":
            y = text_top
        elif place == "bottom":
            y = text_bottom - block
        else:
            y = text_top + (room_height - block) // 2
        y = max(text_top, min(y, text_bottom - block))

        align = scene.get("align") or "center"
        for line in lines:
            line_width = draw.textlength(line, font=font)
            if align == "left":
                x = margin
            elif align == "right":
                x = width - margin - line_width
            else:
                x = (width - line_width) / 2
            draw.text((x, y), line, font=font, fill=text_colour)
            y += trial + spacing

    frame.save(out)
    return out


# ---------- building the video ----------

def speak_scene(scene, plan, folder, number):
    """Make the voice-over for one scene, using nexvoice."""
    words = (scene.get("say") or "").strip()
    if not words:
        return None, None
    voice = dict(plan.get("voice") or {})
    out = folder / ("say-%03d.mp3" % number)
    try:
        sys.path.insert(0, str(HERE.parent / "nexvoice"))
        import nexvoice
    except ImportError:
        raise VideoError("This plan has spoken words, but nexvoice is not set up.\n"
                         "Run:  nexhub install nexvoice")
    try:
        nexvoice.say(words, out, voice.get("name"), voice.get("engine"),
                     voice.get("language"), int(voice.get("rate") or 0), int(voice.get("pitch") or 0))
    except nexvoice.VoiceError as error:
        raise VideoError("Could not speak the words of scene %d.\n%s" % (number, error))
    return out, seconds_of(out)


def make(plan, out, quiet=False):
    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise VideoError("The plan has no scenes. Run 'nexvideo spec' to see the format.")
    for number, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise VideoError("Scene %d is not an object. Run 'nexvideo spec' to see the format." % number)
        if not (scene.get("text") or scene.get("image") or scene.get("say")):
            raise VideoError("Scene %d has nothing in it: no text, no image and nothing to say." % number)
    need_ffmpeg()  # after the plan is checked, so a mistake in the plan is named first
    need_pillow()

    if plan.get("width") and plan.get("height"):
        size = (int(plan["width"]), int(plan["height"]))
    else:
        shape = (plan.get("shape") or "portrait").lower()
        if shape not in SHAPES:
            raise VideoError("shape must be portrait, landscape or square, not %r." % shape)
        size = SHAPES[shape]
    size = (size[0] - size[0] % 2, size[1] - size[1] % 2)
    fps = int(plan.get("fps") or 30)
    every_word = "".join(str(scene.get("text") or "") for scene in scenes)
    font_path = find_font(plan.get("font"), every_word)
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        pieces = []
        for number, scene in enumerate(scenes, 1):
            if not quiet:
                print("Scene %d of %d" % (number, len(scenes)), flush=True)
            voice_path, voice_seconds = speak_scene(scene, plan, folder, number)
            if scene.get("seconds"):
                length = float(scene["seconds"])
            elif voice_seconds:
                length = voice_seconds + 0.5
            else:
                length = 4.0
            if voice_seconds and length < voice_seconds:
                length = voice_seconds + 0.2
            length = max(0.5, round(length, 3))

            picture = draw_scene(scene, plan, font_path, size, folder / ("scene-%03d.png" % number))
            fade = float(scene.get("fade", 0.3) or 0)
            fade = min(fade, length / 2.5)
            filters = ["format=yuv420p"]
            if fade > 0.02:
                filters.insert(0, "fade=t=in:st=0:d=%.3f,fade=t=out:st=%.3f:d=%.3f"
                               % (fade, max(0, length - fade), fade))
            piece = folder / ("piece-%03d.mp4" % number)
            args = ["-loop", "1", "-framerate", str(fps), "-t", "%.3f" % length, "-i", str(picture)]
            if voice_path:
                args += ["-i", str(voice_path), "-af", "apad", "-shortest"]
            else:
                args += ["-f", "lavfi", "-t", "%.3f" % length, "-i", "anullsrc=r=44100:cl=stereo"]
            args += ["-vf", ",".join(filters), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                     "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                     "-t", "%.3f" % length, str(piece)]
            ffmpeg(args, "draw scene %d" % number)
            pieces.append(piece)

        listing = folder / "pieces.txt"
        listing.write_text("".join("file '%s'\n" % p.as_posix() for p in pieces), encoding="utf-8")
        joined = folder / "joined.mp4"
        ffmpeg(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined)],
               "join the scenes together")

        music = plan.get("music")
        if music:
            path = Path(music).expanduser()
            if not path.exists():
                raise VideoError("The music file in the plan is not on disk: %s" % path)
            volume = float(plan.get("music_volume", 0.18))
            ffmpeg(["-i", str(joined), "-stream_loop", "-1", "-i", str(path),
                    "-filter_complex", "[1:a]volume=%.3f[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]" % volume,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)],
                   "add the music")
        else:
            shutil.copy(joined, out)

    return out, seconds_of(out)


# ---------- command line ----------

def main(argv=None):
    parser = argparse.ArgumentParser(prog="nexvideo", description=__doc__.split("\n")[0])
    parser.add_argument("--version", action="version", version="nexvideo " + VERSION)
    jobs = parser.add_subparsers(dest="job", required=True)

    jobs.add_parser("spec", help="print the plan format, with an example")
    jobs.add_parser("check", help="say what is installed and what is missing")

    building = jobs.add_parser("make", help="build the video from a plan")
    building.add_argument("plan", help="path to the plan file, or - to read it from the keyboard")
    building.add_argument("--out", required=True, help="the video file to write, such as launch.mp4")
    building.add_argument("--quiet", action="store_true", help="do not print progress")

    args = parser.parse_args(argv)
    try:
        if args.job == "spec":
            print(spec_text())
            return 0
        if args.job == "check":
            print("nexvideo %s on %s" % (VERSION, SYSTEM))
            print("ffmpeg: %s" % (shutil.which("ffmpeg") or "MISSING, the video cannot be put together"))
            try:
                need_pillow()
                print("pillow: yes")
            except VideoError:
                print("pillow: MISSING, run pip install pillow")
            try:
                print("font:   %s" % find_font())
            except VideoError:
                print("font:   MISSING, give one in the plan")
            try:
                sys.path.insert(0, str(HERE.parent / "nexvoice"))
                import nexvoice
                print("voice:  %s" % (", ".join(nexvoice.engines()) or "no engine, so no spoken words"))
            except ImportError:
                print("voice:  nexvoice is not set up, so no spoken words")
            return 0

        text = sys.stdin.read() if args.plan == "-" else Path(args.plan).expanduser().read_text(encoding="utf-8")
        try:
            plan = json.loads(text)
        except json.JSONDecodeError as error:
            raise VideoError("The plan is not valid JSON (%s). Run 'nexvideo spec' to see the format." % error)
        if not isinstance(plan, dict):
            raise VideoError("The plan must be one JSON object. Run 'nexvideo spec' to see the format.")
        path, length = make(plan, args.out, args.quiet)
        print("Wrote %s%s" % (path, "" if length is None else " (%.1f seconds)" % length))
        return 0
    except VideoError as error:
        print(error, file=sys.stderr)
        return 1
    except FileNotFoundError as error:
        print("Could not find that file: %s" % error.filename, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
