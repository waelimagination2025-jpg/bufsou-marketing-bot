import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_SOURCE = ROOT / "Organic Cream Project" / "app.py"
ANALYTICS_SNIPPET = ROOT / "Organic Cream Project" / "analytics_gtag.html"


class SourceContractTests(unittest.TestCase):
    def test_marketing_app_is_valid_python(self):
        source = APP_SOURCE.read_text(encoding="utf-8")
        ast.parse(source, filename=str(APP_SOURCE))

    def test_analytics_markup_is_separate_from_python_module(self):
        source = APP_SOURCE.read_text(encoding="utf-8")
        self.assertNotIn("<script", source)
        self.assertTrue(ANALYTICS_SNIPPET.is_file())
        self.assertIn("G-SLVG9KJG8H", ANALYTICS_SNIPPET.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
