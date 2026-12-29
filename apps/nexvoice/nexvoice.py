#!/usr/bin/env python3
"""NexVoice: turn text into a speech file, free, on your own computer.

Part of NexHub. No account, no API key, no per-word charge.

It tries the best engine it can find, in this order:
  1. edge-tts    natural voices in many languages, Bangla included. Needs internet.
  2. Windows     the voices already in Windows. Works with no internet.
  3. say         the voice already in macOS. Works with no internet.
  4. espeak-ng   a plain robot voice on Linux. Works with no internet.

Commands:
  nexvoice voices [--language bn]      list the voices you can use
  nexvoice say "text" --out out.mp3    write the speech to a file
  nexvoice check                       say which engines are available
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "0.1.0"
SYSTEM = {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")


class VoiceError(Exception):
    """Something went wrong in a way worth explaining to a person."""


# ---------- finding engines ----------

def has_edge():
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return False


def engines():
    """Every engine available right now, best first."""
    found = []
    if has_edge():
        found.append("edge")
    if SYSTEM == "windows":
        found.append("windows")
    if SYSTEM == "macos" and shutil.which("say"):
        found.append("macos")
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        found.append("espeak")
    return found


def pick_engine(wanted=None):
    available = engines()
    if not available:
        raise VoiceError(
            "No voice engine found. The easiest fix is: pip install edge-tts\n"
            "That gives natural voices in many languages, Bangla included.")
    if wanted:
        if wanted not in available:
            raise VoiceError("%s is not available here. Available: %s" % (wanted, ", ".join(available)))
        return wanted
    return available[0]


# ---------- listing voices ----------

def edge_voices(language=None):
    import asyncio
    import edge_tts

    async def fetch():
        return await edge_tts.list_voices()

    try:
        voices = asyncio.run(fetch())
    except Exception as error:  # network, mostly
        raise VoiceError("Could not reach the voice list (%s). Check your internet, "
                         "or use --engine windows to use the voices already on this computer." % error)
    rows = []
    for voice in voices:
        code = voice.get("ShortName", "")
        if language and not code.lower().startswith(language.lower()):
            continue
        rows.append({"name": code, "language": voice.get("Locale", ""),
                     "gender": voice.get("Gender", ""), "engine": "edge"})
    return rows


def windows_voices():
    script = ("Add-Type -AssemblyName System.Speech;"
              "(New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices()"
              " | ForEach-Object { $_.VoiceInfo.Name + '|' + $_.VoiceInfo.Culture + '|' + $_.VoiceInfo.Gender }")
    done = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    rows = []
    for line in done.stdout.decode("utf-8", "replace").splitlines():
        parts = line.strip().split("|")
        if len(parts) == 3:
            rows.append({"name": parts[0], "language": parts[1], "gender": parts[2], "engine": "windows"})
    return rows


def macos_voices():
    done = subprocess.run(["say", "-v", "?"], stdout=subprocess.PIPE, timeout=60)
    rows = []
    for line in done.stdout.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            rows.append({"name": parts[0], "language": parts[1], "gender": "", "engine": "macos"})
    return rows


def espeak_voices():
    program = shutil.which("espeak-ng") or shutil.which("espeak")
    done = subprocess.run([program, "--voices"], stdout=subprocess.PIPE, timeout=60)
    rows = []
    for line in done.stdout.decode("utf-8", "replace").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 4:
            rows.append({"name": parts[3], "language": parts[1], "gender": "", "engine": "espeak"})
    return rows


def list_voices(language=None, engine=None):
    engine = pick_engine(engine)
    rows = {"edge": lambda: edge_voices(language), "windows": windows_voices,
            "macos": macos_voices, "espeak": espeak_voices}[engine]()
    if language and engine != "edge":
        rows = [r for r in rows if r["language"].lower().startswith(language.lower())]
    return rows


# ---------- speaking ----------

def default_voice(engine, language):
    """A sensible voice when the person did not name one."""
    if engine != "edge":
        return None
    try:
        rows = edge_voices(language)
    except VoiceError:
        return None
    for row in rows:
        if row["gender"] == "Female":
            return row["name"]
    return rows[0]["name"] if rows else None


def say_edge(text, out, voice, rate, pitch):
    import asyncio
    import edge_tts

    def tweak(value, unit=""):
        number = int(value)
        return "%+d%s" % (number, unit or "%")

    async def run():
        speech = edge_tts.Communicate(text, voice, rate=tweak(rate), pitch=tweak(pitch, "Hz"))
        await speech.save(str(out))

    try:
        asyncio.run(run())
    except Exception as error:
        raise VoiceError("The voice service refused this (%s). Check the voice name with: nexvoice voices" % error)


def say_windows(text, out, voice, rate):
    # System.Speech writes WAV, so write WAV and convert only if asked for something else.
    wav = out if out.suffix.lower() == ".wav" else out.with_suffix(".wav")
    speed = max(-10, min(10, round(rate / 10)))
    script = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$s.Rate = %d;" % speed
        + ("$s.SelectVoice('%s');" % voice.replace("'", "''") if voice else "")
        + "$s.SetOutputToWaveFile('%s');" % str(wav).replace("'", "''")
        + "$s.Speak([Console]::In.ReadToEnd());$s.Dispose()")
    done = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                          input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
    if done.returncode != 0 or not wav.exists():
        raise VoiceError(done.stderr.decode("utf-8", "replace").strip()[-300:] or "Windows could not speak this text.")
    if wav != out:
        convert(wav, out)
        wav.unlink(missing_ok=True)


def say_macos(text, out, voice, rate):
    aiff = out.with_suffix(".aiff")
    command = ["say", "-o", str(aiff), "-r", str(max(90, 180 + rate))]
    if voice:
        command += ["-v", voice]
    done = subprocess.run(command + [text], stderr=subprocess.PIPE, timeout=600)
    if done.returncode != 0:
        raise VoiceError(done.stderr.decode("utf-8", "replace").strip()[-300:] or "macOS could not speak this text.")
    convert(aiff, out)
    aiff.unlink(missing_ok=True)


def say_espeak(text, out, voice, rate):
    program = shutil.which("espeak-ng") or shutil.which("espeak")
    wav = out if out.suffix.lower() == ".wav" else out.with_suffix(".wav")
    command = [program, "-w", str(wav), "-s", str(max(80, 175 + rate))]
    if voice:
        command += ["-v", voice]
    done = subprocess.run(command + [text], stderr=subprocess.PIPE, timeout=600)
    if done.returncode != 0 or not wav.exists():
        raise VoiceError(done.stderr.decode("utf-8", "replace").strip()[-300:] or "espeak could not speak this text.")
    if wav != out:
        convert(wav, out)
        wav.unlink(missing_ok=True)


def convert(source, target):
    if not shutil.which("ffmpeg"):
        raise VoiceError("Writing a %s file needs ffmpeg. Either install ffmpeg, or ask for a .wav file instead."
                         % target.suffix.lstrip("."))
    done = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), str(target)],
                          stderr=subprocess.PIPE, timeout=600)
    if done.returncode != 0:
        raise VoiceError(done.stderr.decode("utf-8", "replace").strip()[-300:] or "Could not convert the audio.")


def say(text, out, voice=None, engine=None, language=None, rate=0, pitch=0):
    """Write `text` to the sound file `out`. Returns the path it wrote."""
    text = (text or "").strip()
    if not text:
        raise VoiceError("There is no text to say.")
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    engine = pick_engine(engine)
    if engine == "edge":
        say_edge(text, out, voice or default_voice("edge", language or "en") or "en-US-AriaNeural", rate, pitch)
    elif engine == "windows":
        say_windows(text, out, voice, rate)
    elif engine == "macos":
        say_macos(text, out, voice, rate)
    else:
        say_espeak(text, out, voice, rate)
    if not out.exists() or out.stat().st_size == 0:
        raise VoiceError("The engine finished but wrote no sound.")
    return out


def seconds_of(path):
    """How long a sound file is, when ffprobe is available."""
    if not shutil.which("ffprobe"):
        return None
    done = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                           "-of", "default=nw=1:nk=1", str(path)], stdout=subprocess.PIPE, timeout=60)
    try:
        return round(float(done.stdout.decode().strip()), 2)
    except ValueError:
        return None


# ---------- command line ----------

def main(argv=None):
    parser = argparse.ArgumentParser(prog="nexvoice", description=__doc__.split("\n")[0])
    parser.add_argument("--version", action="version", version="nexvoice " + VERSION)
    jobs = parser.add_subparsers(dest="job", required=True)

    listing = jobs.add_parser("voices", help="list the voices you can use")
    listing.add_argument("--language", help="only this language, such as bn or en-US")
    listing.add_argument("--engine", help="edge, windows, macos or espeak")
    listing.add_argument("--json", action="store_true", help="print JSON")

    speaking = jobs.add_parser("say", help="write speech to a sound file")
    speaking.add_argument("text", help="what to say")
    speaking.add_argument("--out", required=True, help="the sound file to write, such as line.mp3")
    speaking.add_argument("--voice", help="voice name from: nexvoice voices")
    speaking.add_argument("--language", help="pick a voice in this language, such as bn")
    speaking.add_argument("--engine", help="edge, windows, macos or espeak")
    speaking.add_argument("--rate", type=int, default=0, help="speed, -50 slower to 50 faster")
    speaking.add_argument("--pitch", type=int, default=0, help="pitch, -50 to 50")

    jobs.add_parser("check", help="say which engines are available")

    args = parser.parse_args(argv)
    try:
        if args.job == "check":
            available = engines()
            print("nexvoice %s on %s" % (VERSION, SYSTEM))
            print("Engines: %s" % (", ".join(available) if available else "none"))
            print("ffmpeg: %s" % ("yes" if shutil.which("ffmpeg") else "no, so only .wav files"))
            if not available:
                print("\nTo get natural voices in many languages, run: pip install edge-tts")
            return 0
        if args.job == "voices":
            rows = list_voices(args.language, args.engine)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=1))
            elif not rows:
                print("No voices found for that language.")
            else:
                for row in rows[:400]:
                    print("%-32s %-10s %s" % (row["name"], row["language"], row["gender"]))
                print("\n%d voices." % len(rows))
            return 0
        path = say(args.text, args.out, args.voice, args.engine, args.language, args.rate, args.pitch)
        length = seconds_of(path)
        print("Wrote %s%s" % (path, "" if length is None else " (%s seconds)" % length))
        return 0
    except VoiceError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
