import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "dashboard" / "app.py")


class Dashboard(unittest.TestCase):
    def test_every_patch_and_the_toggle_work(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key="patch").value, "1.04")
        app.toggle(key="everyone").set_value(True)
        for version in ("1.04", "1.08.01", "1.09.01", "1.11", "2.00.02", "2.02", "2.03.01"):
            app.selectbox(key="patch").set_value(version).run()
            self.assertFalse(app.exception, version)
            self.assertIn(version, " ".join(text.value for text in app.markdown))

    def test_a_character_can_be_chosen(self):
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.selectbox(key="character_1.04").set_value("Dragunov").run()
        self.assertFalse(app.exception)
        self.assertIn("**Nerfed** in 1.04", " ".join(text.value for text in app.markdown))


if __name__ == "__main__":
    unittest.main()
