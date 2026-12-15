import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from utils.archive import ARCHIVE_NAME, archive_run


class ArchiveTest(unittest.TestCase):
    def test_archive_replaces_previous_snapshot(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir) / "repo"
            scripts = repo / "Scripts"
            scripts.mkdir(parents=True)
            code = scripts / "model.py"
            code.write_text("version = 1\n", encoding="utf-8")
            removed_code = scripts / "removed.py"
            removed_code.write_text("old code", encoding="utf-8")
            (scripts / "old_run.log").write_text("old log", encoding="utf-8")
            (scripts / "project.emp").write_text("project", encoding="utf-8")
            ignored = scripts / "tests" / "test_data" / "Results"
            ignored.mkdir(parents=True)
            (ignored / "generated.txt").write_text("old result", encoding="utf-8")
            test_basedata = scripts / "tests" / "test_data" / "Base_input_data"
            test_basedata.mkdir()
            (test_basedata / "heavy.omx").write_text("matrix", encoding="utf-8")
            (repo / ".git").mkdir()
            (repo / ".git" / "config").write_text("git metadata", encoding="utf-8")

            baseline = repo / "basedata"
            forecast = Path(temp_dir) / "forecast"
            baseline.mkdir()
            forecast.mkdir()
            (baseline / "base.csv").write_text("base", encoding="utf-8")
            (forecast / "forecast.csv").write_text("forecast", encoding="utf-8")
            emme = Path(temp_dir) / "project.emp"
            emme.write_text("project", encoding="utf-8")
            (forecast / "scenario.emp").write_text("forecast project", encoding="utf-8")
            args = SimpleNamespace(
                results_path=str(repo / "Results"), scenario_name="scenario",
                baseline_data_path=str(baseline), forecast_data_path=str(forecast),
                emme_path=str(emme))

            previous_archive = repo / "Results" / "scenario" / ARCHIVE_NAME
            previous_archive.parent.mkdir(parents=True)
            with ZipFile(previous_archive, "w") as archive:
                archive.writestr("model-system/old-run.txt", "stale")
                archive.writestr("inputs/emme/project.emp", "old project")

            archive_path = archive_run(args, repo)
            self.assertEqual(archive_path, previous_archive.resolve())
            with ZipFile(archive_path) as archive:
                self.assertEqual(archive.read("model-system/Scripts/model.py").strip(), b"version = 1")
                self.assertEqual(archive.read("inputs/forecast/forecast.csv"), b"forecast")
                self.assertFalse(any(name.startswith("inputs/baseline/")
                                     for name in archive.namelist()))
                self.assertFalse(any(name.startswith("model-system/basedata/")
                                     for name in archive.namelist()))
                self.assertFalse(any(name.startswith(
                    "model-system/Scripts/tests/test_data/Base_input_data/")
                    for name in archive.namelist()))
                self.assertIn("model-system/Scripts/removed.py", archive.namelist())
                self.assertNotIn("inputs/emme/project.emp", archive.namelist())
                self.assertNotIn("model-system/old-run.txt", archive.namelist())
                self.assertNotIn("inputs/forecast/scenario.emp", archive.namelist())
                self.assertNotIn("model-system/Scripts/project.emp", archive.namelist())
                self.assertNotIn("model-system/Scripts/old_run.log", archive.namelist())
                self.assertNotIn("model-system/Scripts/tests/test_data/Results/generated.txt",
                                 archive.namelist())
                self.assertNotIn("model-system/.git/config", archive.namelist())
                self.assertFalse(any("model-system/Results/" in name
                                     for name in archive.namelist()))
                self.assertEqual(json.loads(archive.read("manifest.json"))["arguments"]
                                 ["scenario_name"], "scenario")

            code.write_text("version = 2\n", encoding="utf-8")
            removed_code.unlink()
            archive_run(args, repo)
            with ZipFile(archive_path) as archive:
                self.assertEqual(archive.read("model-system/Scripts/model.py").strip(), b"version = 2")
                self.assertNotIn("model-system/Scripts/removed.py", archive.namelist())
                self.assertFalse(any(name.startswith("inputs/emme/")
                                     for name in archive.namelist()))
