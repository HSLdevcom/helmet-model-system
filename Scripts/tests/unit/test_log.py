import logging
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import utils.log as log


class LogTest(unittest.TestCase):
    def test_existing_log_is_archived_for_each_run(self):
        logger = logging.getLogger()
        previous_handlers = logger.handlers[:]
        previous_filename = log.filename
        temp_dir = tempfile.TemporaryDirectory()
        try:
            scenario_dir = Path(temp_dir.name) / "scenario"
            scenario_dir.mkdir()
            active = scenario_dir / "scenario.log"
            active.write_text("first run\n", encoding="utf-8")
            timestamp = datetime(2024, 1, 2, 3, 4).timestamp()
            os.utime(active, (timestamp, timestamp))
            args = SimpleNamespace(
                log_format=None, log_level="INFO",
                results_path=temp_dir.name, scenario_name="scenario")

            log.initialize(args)
            self.assertEqual(log.filename, str(active))
            archived = scenario_dir / "scenario_2024-01-02_03-04.log"
            self.assertEqual(archived.read_text(encoding="utf-8"), "first run\n")
            log.info("second run")
            self.assertIn("second run", active.read_text(encoding="utf-8"))

            os.utime(active, (timestamp, timestamp))
            log.initialize(args)
            second_archive = scenario_dir / "scenario_2024-01-02_03-04_2.log"
            self.assertIn("second run", second_archive.read_text(encoding="utf-8"))
            self.assertEqual(active.read_text(encoding="utf-8"), "")
            self.assertEqual(archived.read_text(encoding="utf-8"), "first run\n")
        finally:
            for handler in logger.handlers[:]:
                if handler not in previous_handlers:
                    logger.removeHandler(handler)
                    handler.close()
            log._file_handler = None
            log.filename = previous_filename
            temp_dir.cleanup()
