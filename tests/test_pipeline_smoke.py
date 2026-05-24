"""Artifact smoke checks after quick pipeline."""

from pathlib import Path
import unittest


class PipelineSmokeTests(unittest.TestCase):
    """Entrypoint checks."""

    def test_pipeline_entrypoint_exists(self):
        """One-click pipeline file is part of the project."""
        self.assertTrue(Path("scripts/run_pipeline.py").exists())
