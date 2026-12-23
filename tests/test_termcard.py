import pathlib
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import termcard as t  # noqa: E402


def card(text, run=False):
    settings, lines = t.read(text)
    if run:
        lines = t.run_commands(lines, ".")
    svg = t.draw(settings, lines)
    ET.fromstring(svg)  # must be valid
    return svg


class Test(unittest.TestCase):
    def test_settings(self):
        settings, lines = t.read("title: A & B\nspeed: 2\n\n$ go\nnote: not a setting\n")
        self.assertEqual((settings["title"], settings["speed"], lines), ("A & B", 2.0, ["$ go", "note: not a setting"]))
        for bad in ("theme: pink\n$ a", "speed: fast\n$ a", "speed: 0\n$ a"):
            self.assertRaises(SystemExit, t.read, bad)

    def test_line_kinds(self):
        self.assertEqual(t.pieces("$ ls"), [("purple", True, "$ "), ("text", False, "ls")])
        self.assertEqual(t.pieces("+ ok"), [("green", False, "ok")])
        self.assertEqual(t.pieces("! no"), [("red", False, "no")])
        self.assertEqual(t.pieces("# hm"), [("gray", False, "# hm")])
        self.assertEqual(t.pieces(""), [])
        self.assertEqual(t.pieces("\0+ real output"), [("text", False, "+ real output")])

    def test_terminal_colors(self):
        self.assertEqual(t.pieces("\0a\x1b[1;32mb\x1b[0mc\x1b[2K\x1b[91md"),
                         [("text", False, "a"), ("green", True, "b"), ("text", False, "c"), ("red", False, "d")])

    def test_text_is_escaped(self):
        svg = card("title: <x> \"y\"\n$ echo '<b>' && true\n<script>alert(1)</script>")
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;", svg)

    def test_columns(self):
        self.assertEqual([t.cells(x) for x in ("abc", "é", "e\u0301", "日本", "👋", "")], [3, 1, 1, 4, 2, 0])

    def test_works_inside_an_image(self):
        svg = card("$ a\nb")
        for forbidden in ("<script", "href", "url(", "@import"):
            self.assertNotIn(forbidden, svg)
        self.assertIn("prefers-reduced-motion", svg)
        self.assertIn("prefers-color-scheme", svg)
        self.assertNotIn("prefers-color-scheme", card("theme: dark\n$ a"))
        self.assertIn("infinite", card("loop: yes\n$ a"))

    def test_run(self):
        python = f'"{sys.executable}"'
        svg = card(f'$ {python} -c "print(6*7)"\nold output\n# kept', run=True)
        self.assertIn(">42</text>", svg)
        self.assertIn("# kept", svg)
        self.assertNotIn("old output", svg)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            script = pathlib.Path(folder) / "a.txt"
            script.write_text("$ hi\n", encoding="utf-8")
            go = lambda *args: subprocess.run([sys.executable, ROOT / "termcard.py", script, *args], capture_output=True).returncode
            self.assertEqual(go("--check"), 1)
            self.assertEqual((go(), go("--check")), (0, 0))
            script.write_text("$ hello\n", encoding="utf-8")
            self.assertEqual(go("--check"), 1)
            self.assertNotEqual(go("-o", str(script)), 0)


if __name__ == "__main__":
    unittest.main()
