import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from printgate import checks, conditions, evidence, gate, gcode, slicer


def wall(feature, x0, x1, y, e=1):
    return [f"; FEATURE: {feature}", f"G1 X{x0} Y{y}", f"G1 X{x1} Y{y} E{e}"]


def write(layers, path, head=("; printer_model = Bambu Lab P2S",)):
    out = list(head)
    for n, body in enumerate(layers, 1):
        out += ["; CHANGE_LAYER", f"; Z_HEIGHT: {n * 0.2:.1f}"] + body
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


class Toolpath(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "a.gcode")

    def rules(self, layers, **kw):
        write(layers, self.path, **kw)
        return {(f.rule, f.level) for f in checks.run(self.path, printer="P2S")[1]}

    def test_plain_wall_passes(self):
        self.assertEqual(self.rules([wall("Outer wall", 0, 100, 50) + wall("Inner wall", 0, 100, 50.4)] * 100), set())

    def test_skipped_layers_leave_a_wall_in_air(self):
        base = wall("Outer wall", 0, 100, 50)
        strip = wall("Outer wall", 0, 90, 60)
        self.assertIn(("wall-in-air", "stop"), self.rules([base + strip] * 20 + [base] * 3 + [base + strip] * 5))

    def test_wall_over_support_is_not_in_air(self):
        base = wall("Outer wall", 0, 100, 50)
        self.assertEqual(self.rules([base + wall("Support", 0, 90, 60)] * 20 + [base + wall("Outer wall", 0, 90, 60)] * 5), set())

    def test_slanted_backing_boundary_is_found(self):
        layers = [wall("Outer wall", 0, 200, 50) + wall("Inner wall", 0, 20 + 4 * (n % 40), 50.4) for n in range(150)]
        self.assertIn("wall-backing", {rule for rule, _ in self.rules(layers)})

    def test_tidy_backing_edge_is_a_note_not_a_stop(self):
        layer = wall("Outer wall", 0, 100, 50) + wall("Inner wall", 40, 100, 50.4)
        self.assertEqual(self.rules([layer] * 100), {("wall-backing-edge", "note")})

    def test_wall_that_starts_after_a_long_move_on_a_few_layers(self):
        plain = wall("Inner wall", 150, 0, 50.4) + wall("Outer wall", 0, 150, 50)
        jump = wall("Inner wall", 0, 150, 50.4) + wall("Outer wall", 0, 150, 50)
        self.assertEqual(self.rules([plain] * 20 + [jump] * 4 + [plain] * 6 + [jump] * 5 + [plain] * 20), {("wall-start-jump", "note")})
        self.assertEqual(self.rules([jump] * 60), set())      # every layer the same: no bars
        self.assertEqual(self.rules([plain] * 20 + [jump] * 30 + [plain] * 20), set())   # a tall zone is not a bar

    def test_wrong_printer_and_first_layer_pattern(self):
        head = ("; printer_model = Bambu Lab A1", "; bottom_surface_pattern = concentric")
        got = {r for r, _ in self.rules([wall("Outer wall", 0, 100, 50)] * 5, head=head)}
        self.assertEqual(got, {"wrong-printer", "first-layer-pattern"})

    def test_full_circle_arc(self):
        self.assertGreater(len(gcode.arc(10, 0, 10, 0, -10, 0, True)), 50)


class Conditions(unittest.TestCase):
    def measure(self, feed, box=None):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.gcode")
            write([["M106 S255", f"G1 F{feed}"] + wall("Outer wall", 0, 100, 50)] * 5, path)
            return conditions.measure(path, box=box)

    def test_slowed_piece_is_different(self):
        self.assertTrue(conditions.report(self.measure(12000), self.measure(12000))[1])
        self.assertFalse(conditions.report(self.measure(12000), self.measure(8500))[1])

    def test_box_with_nothing_in_it_is_not_called_the_same(self):
        self.assertFalse(conditions.report(self.measure(12000), self.measure(12000, (500, 600, 0, 1, 0, 1)))[1])
        empty = self.measure(12000, (500, 600, 0, 1, 90, 91))
        self.assertFalse(conditions.report(empty, empty)[1])


@unittest.skipUnless(os.path.exists(slicer.BIN), "needs Bambu Studio")
class Project(unittest.TestCase):
    def test_changed_settings_are_listed(self):
        import zipfile
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "JOB.3MF")
            slicer.make_project([os.path.join(root, "evidence/2026-12-17-hook-v3/hook-v3.stl")], out, "Bambu Lab P2S 0.4 nozzle",
                                "0.20mm Standard @BBL P2S", "Bambu PLA Basic @BBL P2S", {"brim_width": "5"})
            cfg = json.loads(zipfile.ZipFile(out).read("Metadata/project_settings.config"))
        self.assertEqual((cfg["printer_model"], cfg["brim_width"], cfg["different_settings_to_system"][0]), ("Bambu Lab P2S", "5", "brim_width"))


class Gate(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        p = mock.patch.dict(os.environ, {"PRINT_GATE_HOME": self.dir.name})
        p.start()
        self.addCleanup(p.stop)
        self.file = os.path.join(self.dir.name, "my part.3MF")
        with open(self.file, "wb") as f:
            f.write(b"one")
        self.open = f'open -g -a BambuStudio "{self.file}"'

    def test_unchecked_stopped_passed_edited(self):
        self.assertIn("has not been checked", gate.why_not(self.open, "/"))
        bad = [checks.Finding("wall-in-air", "stop", "x")]
        gate.write_slip(self.file, bad)
        self.assertIn("did not pass", gate.why_not(self.open, "/"))
        gate.write_slip(self.file, bad, ok="go ahead")
        self.assertIsNone(gate.why_not(self.open, "/"))
        with open(self.file, "ab") as f:
            f.write(b"two")
        self.assertIn("has not been checked", gate.why_not(self.open, "/"))

    def test_other_commands_are_left_alone(self):
        for c in ("ls *.3mf", "open -a BambuStudio", "echo open x.3mf", "python3 -m printgate check a.3mf"):
            self.assertIsNone(gate.why_not(c, "/"), c)

    def test_variables_are_refused(self):
        self.assertIsNotNone(gate.why_not('F=x.3mf; open -a BambuStudio "$F"', "/"))

    def test_broken_input_is_denied(self):
        out = io.StringIO()
        event = {"tool_input": {"command": 'open "x.3mf'}, "cwd": "/"}
        with mock.patch("sys.stdin", io.StringIO(json.dumps(event))), mock.patch("sys.stdout", out):
            gate.hook()
        self.assertIn("deny", out.getvalue())


    def test_hook_script_works_from_any_folder(self):
        import subprocess
        script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hook.py")
        event = json.dumps({"tool_input": {"command": self.open}, "cwd": "/"})
        got = subprocess.run([sys.executable, script], input=event, capture_output=True, text=True, cwd="/")
        self.assertIn("deny", got.stdout)
        self.assertEqual(subprocess.run([sys.executable, script], input="not json", capture_output=True, text=True, cwd="/").returncode, 2)


class Evidence(unittest.TestCase):
    def test_records_load_and_pending_is_not_scored(self):
        records = evidence.load()
        self.assertTrue(records)
        scored = [r for r in records if not r.get("pending")]
        self.assertEqual(evidence.score(records), evidence.score(scored))


if __name__ == "__main__":
    unittest.main()
