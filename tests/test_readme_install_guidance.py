#!/usr/bin/env python3
"""Regression checks for ViennaRNA installation guidance."""

from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class ReadmeInstallGuidanceTests(unittest.TestCase):
    def test_troubleshooting_command_includes_runtime_dependencies(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "fastmcp install claude-code src/server.py --name ViennaRNA",
            readme,
        )
        self.assertIn("--with loguru", readme)
        self.assertIn("--with numpy", readme)
        self.assertIn("--with viennarna", readme)

    def test_troubleshooting_documents_uv_free_fallback(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("claude mcp add ViennaRNA", readme)
        self.assertIn("If uv is unavailable", readme)


if __name__ == "__main__":
    unittest.main()
