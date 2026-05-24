"""Data discovery and split tests."""

from pathlib import Path
import unittest

import pandas as pd

from src.data.inspect import locate_mooccube
from src.data.splitter import split_interactions


class DataTests(unittest.TestCase):
    """Data-path and split behavior checks."""

    def test_split_keeps_test_per_user(self):
        """Each retained user has one test row."""
        frame = pd.DataFrame({"student_id": ["u1", "u1", "u2", "u2"], "course_id": ["a", "b", "a", "c"], "timestamp": ["", "", "", ""]})
        split = split_interactions(frame, 2, 1)
        self.assertEqual(set(split.test["student_id"]), {"u1", "u2"})

    def test_locate_current_mooccube_if_present(self):
        """Current workspace discovery resolves nested MOOCCube when dataset exists."""
        if Path("data/MOOCCube").exists():
            self.assertIn("MOOCCube", str(locate_mooccube(["data/MOOCCube"], Path.cwd())))
