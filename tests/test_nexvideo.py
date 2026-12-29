"""Tests for NexVideo: it must build exactly what the plan says, or explain why not."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "apps" / "nexvideo"))
sys.path.insert(0, str(ROOT / "apps" / "nexvoice"))
import nexvideo  # noqa: E402
import nexvoice  # noqa: E402

HAS_FFMPEG = bool(shutil.which("ffmpeg"))
try:
    from PIL import Image  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

needs_tools = unittest.skipUnless(HAS_FFMPEG and HAS_PILLOW, "needs ffmpeg and pillow")


def seconds(path):
    return nexvideo.seconds_of(path) or 0


class PlanFormat(unittest.TestCase):
    def test_the_example_matches_the_settings_it_documents(self):
        """An AI reads the spec and copies the example, so the two must agree."""
        for key in nexvideo.EXAMPLE:
            self.assertIn(key, nexvideo.SPEC_HELP, "%s is in the example but not explained" % key)
        for scene in nexvideo.EXAMPLE["scenes"]:
            for key in scene:
                self.assertIn(key, nexvideo.SCENE_HELP, "%s is in a scene but not explained" % key)

    def test_the_spec_shows_the_example(self):
        text = nexvideo.spec_text()
        self.assertIn("scenes", text)
        self.assertIn("NexHub", text)


class BadPlans(unittest.TestCase):
    def test_a_plan_with_no_scenes_is_refused(self):
        with self.assertRaises(nexvideo.VideoError):
            nexvideo.make({"scenes": []}, "never.mp4")

    def test_an_empty_scene_is_refused(self):
        with self.assertRaises(nexvideo.VideoError) as caught:
            nexvideo.make({"scenes": [{"seconds": 2}]}, "never.mp4")
        self.assertIn("nothing in it", str(caught.exception))

    def test_an_unknown_shape_is_refused(self):
        with self.assertRaises(nexvideo.VideoError):
            nexvideo.make({"shape": "round", "scenes": [{"text": "hi"}]}, "never.mp4")

    @needs_tools
    def test_a_missing_picture_is_named(self):
        with self.assertRaises(nexvideo.VideoError) as caught:
            nexvideo.make({"scenes": [{"image": "not-here.png", "seconds": 1}]}, "never.mp4", quiet=True)
        self.assertIn("not-here.png", str(caught.exception))


class Fonts(unittest.TestCase):
    @unittest.skipUnless(HAS_PILLOW, "needs pillow")
    def test_a_latin_font_cannot_draw_bangla(self):
        """The worst failure is silent boxes, so this must be caught."""
        latin = nexvideo.find_font(None, "hello")
        self.assertTrue(nexvideo.missing_glyphs(latin, "বাংলা"),
                        "a Latin-only font was reported as able to draw Bangla")

    @unittest.skipUnless(HAS_PILLOW, "needs pillow")
    def test_a_font_can_draw_its_own_letters(self):
        latin = nexvideo.find_font(None, "hello")
        self.assertEqual(nexvideo.missing_glyphs(latin, "Hello World"), set())

    @unittest.skipUnless(HAS_PILLOW, "needs pillow")
    def test_letters_no_font_can_draw_stop_the_build(self):
        plan = {"scenes": [{"text": "বাংলা লেখা", "seconds": 1}]}
        try:
            nexvideo.find_font(None, "বাংলা")
        except nexvideo.VideoError:
            with self.assertRaises(nexvideo.VideoError) as caught:
                nexvideo.make(plan, "never.mp4")
            self.assertIn("empty boxes", str(caught.exception))


@needs_tools
class Building(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def test_scene_lengths_add_up(self):
        plan = {"scenes": [{"text": "one", "seconds": 2}, {"text": "two", "seconds": 3}]}
        out, length = nexvideo.make(plan, self.folder / "a.mp4", quiet=True)
        self.assertTrue(out.exists())
        self.assertAlmostEqual(length, 5, delta=0.4)

    def test_a_silent_scene_lasts_four_seconds_by_default(self):
        out, length = nexvideo.make({"scenes": [{"text": "hi"}]}, self.folder / "b.mp4", quiet=True)
        self.assertAlmostEqual(length, 4, delta=0.4)

    def test_spoken_words_decide_the_length(self):
        """A scene must never cut its own voice-over off."""
        def pretend(text, out, *rest, **options):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                            "-i", "sine=frequency=440:duration=6", str(out)], check=True)
            return Path(out)
        real, nexvoice.say = nexvoice.say, pretend
        try:
            out, length = nexvideo.make({"scenes": [{"text": "hi", "say": "a long line"}]},
                                        self.folder / "c.mp4", quiet=True)
        finally:
            nexvoice.say = real
        self.assertGreaterEqual(length, 6, "the scene ended before the voice did")

    def test_the_shape_is_what_was_asked_for(self):
        out, _ = nexvideo.make({"shape": "landscape", "scenes": [{"text": "hi", "seconds": 1}]},
                               self.folder / "d.mp4", quiet=True)
        done = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                               "-show_entries", "stream=width,height", "-of", "csv=p=0", str(out)],
                              stdout=subprocess.PIPE, check=True)
        self.assertEqual(done.stdout.decode().strip().strip(","), "1920,1080")

    def test_the_same_plan_twice_gives_the_same_video(self):
        """This is the promise: what was asked for, not what a model felt like."""
        plan = {"scenes": [{"text": "steady", "seconds": 2, "fade": 0}]}
        first, _ = nexvideo.make(plan, self.folder / "e1.mp4", quiet=True)
        second, _ = nexvideo.make(plan, self.folder / "e2.mp4", quiet=True)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_a_long_word_shrinks_instead_of_breaking(self):
        from PIL import Image, ImageDraw, ImageFont
        font_path = nexvideo.find_font(None, "A")
        sheet = Image.new("RGB", (1080, 1920))
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype(font_path, 100)
        lines = nexvideo.wrap_to_width(draw, "EXTRAORDINARILY", font, 400)
        self.assertEqual(lines, ["EXTRAORDINARILY"], "a whole word must stay whole")
        cut = nexvideo.wrap_to_width(draw, "EXTRAORDINARILY", font, 400, split_words=True)
        self.assertGreater(len(cut), 1, "as a last resort it must still fit the frame")


class VoiceTool(unittest.TestCase):
    def test_it_says_what_is_available(self):
        self.assertIsInstance(nexvoice.engines(), list)

    def test_empty_text_is_refused(self):
        with self.assertRaises(nexvoice.VoiceError):
            nexvoice.say("   ", "never.mp3")

    def test_an_unknown_engine_is_refused(self):
        if not nexvoice.engines():
            self.skipTest("no engine here")
        with self.assertRaises(nexvoice.VoiceError) as caught:
            nexvoice.say("hello", "never.mp3", engine="nonesuch")
        self.assertIn("nonesuch", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
