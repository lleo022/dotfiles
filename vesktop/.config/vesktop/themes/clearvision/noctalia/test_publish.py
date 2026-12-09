import contextlib
import colorsys
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

import publish as p


class Colors(unittest.TestCase):
    def test_full_hue_range_and_modes(self):
        for degree in range(360):
            hue = degree / 360
            color = "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(hue, .5, 1))
            for mode in ("dark", "light"):
                pair = p.accents(dict(primary=color, mode=mode, image=""))
                for value, original in zip(pair, (p.MAIN, p.HOVER)):
                    h, _, s = colorsys.rgb_to_hls(*p.rgb(value))
                    original_s = colorsys.rgb_to_hls(*p.rgb(original))[2]
                    self.assertLess(abs(s - original_s), .02)
                    self.assertLess(min(abs(h-hue), 1-abs(h-hue)), .005)
                    self.assertLess(abs(p.luminance(p.rgb(value)) - p.luminance(p.rgb(original))), .003)

    def test_hues_and_luminance(self):
        for color in ("#ff0000", "#ffff00", "#00ff00", "#00ffff", "#0000ff",
                      "#ff00ff", "#f0faee", "#080801", "#fefeff"):
            pair = p.accents(dict(primary=color, mode="dark", image=""))
            for value, original in zip(pair, (p.MAIN, p.HOVER)):
                self.assertLess(abs(p.luminance(p.rgb(value)) - p.luminance(p.rgb(original))), .003)
            self.assertGreater(p.luminance(p.rgb(pair[0])), p.luminance(p.rgb(pair[1])))
            self.assertEqual(pair, p.accents(dict(primary=color, mode="dark", image="")))

    def test_reject_invalid(self):
        for color in (None, "", "{{ colors.primary.default.hex }}", "red", "#123", "#123456ff",
                      "#ffffff", "#000000", "#888888", "#123456; color:red", 123):
            with self.assertRaises(ValueError):
                p.accents(dict(primary=color, mode="dark", image=""))
        for data in ({}, [], dict(primary="#ff0000", mode="auto", image=""),
                     dict(primary="#ff0000", mode="light", image=None)):
            with self.assertRaises(ValueError):
                p.accents(data)


class Publication(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name) / "state"
        self.output = Path(self.temp.name) / "theme.css"

    def run_action(self, action):
        with contextlib.redirect_stderr(io.StringIO()):
            return p.run(action, self.state, self.output)

    def stage(self, text=None):
        (self.state / "palette.json").write_text(text if text is not None else
            json.dumps(dict(primary="#00ff00", mode="dark", image='quote" backslash\\ newline\n')))

    def test_success_and_failure_restore_blue(self):
        self.run_action("begin")
        self.assertEqual(self.output.read_text(), p.stylesheet())
        self.stage()
        self.assertEqual(self.run_action("publish"), 0)
        self.assertNotEqual(self.output.read_text(), p.stylesheet())
        self.run_action("begin")
        self.assertFalse((self.state / "palette.json").exists())
        self.assertEqual(self.run_action("publish"), 1)
        self.assertEqual(self.output.read_text(), p.stylesheet())

    def test_bad_and_stale_staging(self):
        for text in ("", "{", "{}", "{{ unresolved }}", "x" * 33000):
            self.run_action("begin")
            self.stage(text)
            self.assertEqual(self.run_action("publish"), 1)
            self.assertEqual(self.output.read_text(), p.stylesheet())
        self.run_action("begin")
        self.stage()
        os.utime(self.state / "palette.json", ns=(1, 1))
        self.assertEqual(self.run_action("publish"), 1)
        # A successful publish consumes its pending marker; output cannot be replayed.
        self.run_action("begin")
        self.stage()
        self.assertEqual(self.run_action("publish"), 0)
        self.assertEqual(self.run_action("publish"), 1)

    def test_dedup_atomic_and_symlink(self):
        self.run_action("fallback")
        before = self.output.stat().st_mtime_ns
        self.run_action("fallback")
        self.assertEqual(self.output.stat().st_mtime_ns, before)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: p.atomic_write(self.output, p.stylesheet()), range(12)))
        self.assertEqual(self.output.read_text(), p.stylesheet())
        self.output.unlink()
        target = self.output.with_name("target")
        target.write_text("untouched")
        self.output.symlink_to(target)
        with self.assertRaises(OSError):
            self.run_action("fallback")
        self.assertEqual(target.read_text(), "untouched")


if __name__ == "__main__":
    unittest.main()
