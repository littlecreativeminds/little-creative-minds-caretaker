import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "site" / "studio"


class StudioThemeLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (STUDIO / "themes.html").read_text(encoding="utf-8")
        cls.index = (STUDIO / "index.html").read_text(encoding="utf-8")

    def test_all_fourteen_theme_ids_are_present_once(self):
        ids = re.findall(r"\{id:'([a-z0-9-]+)',name:", self.page)
        self.assertEqual(len(ids), 14)
        self.assertEqual(len(set(ids)), 14)
        self.assertIn("valentines-day", ids)
        self.assertIn("st-patricks-day", ids)
        self.assertIn("fourth-of-july", ids)
        self.assertIn("new-years", ids)

    def test_palette_values_are_hex_colors(self):
        palette_objects = re.findall(r"p:\\{([^}]+)\\}", self.page)
        self.assertEqual(len(palette_objects), 14)
        palette_values = []
        for palette in palette_objects:
            palette_values.extend(re.findall(r"(?:pink|purple|turq|yellow|coral|lpink|white|ink):'([^']+)'", palette))
        self.assertEqual(len(palette_values), 14 * 8)
        self.assertTrue(all(re.fullmatch(r"#[0-9A-Fa-f]{6}", value) for value in palette_values))

    def test_theme_drafts_use_existing_private_version_table(self):
        self.assertIn("from('studio_content_versions').insert", self.page)
        self.assertIn("created_by:user.id", self.page)
        self.assertIn("status:'draft'", self.page)
        self.assertIn("activation_status:'draft_only'", self.page)

    def test_preview_is_sandboxed_without_script_execution(self):
        self.assertRegex(self.page, r'<iframe[^>]*sandbox="allow-same-origin"')
        self.assertNotRegex(self.page, r'<iframe[^>]*sandbox="[^"]*allow-scripts')

    def test_live_activation_is_not_enabled(self):
        self.assertIn("Live activation and one-tap restoration are intentionally locked", self.page)
        self.assertIn("nothing here is published", self.page.lower())

    def test_theme_library_is_linked_from_private_studio(self):
        self.assertIn('href="/studio/themes.html">Holiday themes</a>', self.index)


if __name__ == "__main__":
    unittest.main()
