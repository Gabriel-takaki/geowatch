import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from dams_br import FIELDS, SRC, build, check_total, fetch, parse


def dam(number=1, level=1, point=(-44.4, -20.1), **extra):
    return dict(
        geometry=dict(type="Point", coordinates=list(point)) if point else None,
        properties={
            **dict.fromkeys(FIELDS),
            "IDBarragem": number,
            "NMBarragem": f" Dam {number} ",
            "SGEstado": "MG",
            "NMMunicipio": "BARÃO DE COCAIS",
            "IDNivelEmergencial": level,
            **extra,
        },
    )


class DamChecks(unittest.TestCase):
    def test_the_most_severe_level_comes_first_with_readable_names(self):
        rows = parse(
            dict(features=[dam(1, 0), dam(2, 3), dam(3, 1)]),
            {"barão de cocais": "Barão de Cocais"},
        )
        self.assertEqual([r["level"] for r in rows], ["emergency3", "emergency1", "alert"])
        self.assertEqual((rows[0]["name"], rows[0]["city"]), ("Dam 2", "Barão de Cocais"))

    def test_an_incomplete_answer_stops_the_build(self):
        for body in (
            {},
            dict(error=dict(code=500)),
            dict(features=[]),
            dict(features=[dam()], exceededTransferLimit=True),
            dict(features=[dam()], properties=dict(exceededTransferLimit=True)),
            dict(features=[dam(level=4)]),
            dict(features=[dam(level=None)]),
            dict(features=[dam(point=None)]),
            dict(features=[dam(point=(0, 0))]),
            dict(features=[dam(NMBarragem=" ")]),
            dict(features=[dam(), dam()]),
        ):
            with self.assertRaises(ValueError):
                parse(body, {})

    def test_a_sharp_drop_stops_the_build(self):
        check_total([1] * 40, 75)
        check_total([1], 0)
        with self.assertRaises(ValueError):
            check_total([1] * 37, 75)

    def test_a_real_drop_or_a_damaged_copy_can_be_recovered(self):
        few = dict(features=[dam(n) for n in range(1, 31)])
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            path = Path(folder) / "dams" / "br.json"
            path.parent.mkdir()
            with patch("dams_br.fetch", return_value=few):
                path.write_text(json.dumps(dict(rows=[0] * 80)))
                with self.assertRaises(ValueError):
                    build(Path(folder))
                for damaged in (None, '{"at":', "[]", "{}"):
                    path.unlink(missing_ok=True)
                    if damaged:
                        path.write_text(damaged)
                    with self.assertRaises(ValueError):
                        build(Path(folder))
                    self.assertEqual(path.read_text() if path.exists() else None, damaged)
                build(Path(folder), confirm_drop=True)
                self.assertEqual(len(json.loads(path.read_text())["rows"]), 30)

    def test_a_brief_failure_is_tried_again(self):
        answers = [OSError(), StringIO('{"features": []}')]
        with patch("urllib.request.urlopen", side_effect=answers), patch("time.sleep"):
            self.assertEqual(fetch(), {"features": []})
        with patch("urllib.request.urlopen", side_effect=OSError), patch("time.sleep"):
            with self.assertRaises(OSError):
                fetch()

    def test_an_output_folder_keeps_the_bundled_copy_and_the_last_good_one(self):
        bundled = (SRC / "dams-br.json").read_bytes()
        full = dict(features=[dam(n) for n in range(1, 81)])
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            path = Path(folder) / "dams" / "br.json"
            with patch("dams_br.fetch", return_value=full):
                build(Path(folder))
            saved = path.read_bytes()
            self.assertEqual(len(json.loads(saved)["rows"]), 80)
            with patch("dams_br.fetch", return_value=dict(features=[])):
                with self.assertRaises(ValueError):
                    build(Path(folder))
            self.assertEqual(path.read_bytes(), saved)
        self.assertEqual((SRC / "dams-br.json").read_bytes(), bundled)

    def test_the_operator_is_never_requested(self):
        self.assertNotIn("NMMinerador", FIELDS)


if __name__ == "__main__":
    unittest.main()
