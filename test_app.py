"""Streamlit state, navigation and download integration checks."""

from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()

    def check_view(self, text, charts=2):
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)
        self.assertEqual(len(self.app.get("plotly_chart")), charts)
        self.assertIn(text, " ".join(t.proto.body for t in self.app.get("html")))

    def navigate(self, name):
        self.app.button_group(key="view").select(name).run()

    def test_regional_forecast_and_sources(self):
        self.check_view("3,643,083")
        self.assertEqual(len(self.app.dataframe[1].value), 26)
        self.navigate("Forecast")
        self.check_view("289,051")
        self.app.selectbox[-1].select("Linear trend").run()
        self.check_view("436,086")
        self.navigate("Overview")
        self.app.selectbox(key="region").select("India").run()
        self.check_view("121,589,911")
        self.assertEqual(len(self.app.dataframe), 1)
        self.navigate("Forecast")
        self.check_view("5,492,288")
        self.navigate("Methods")
        self.check_view("approved unit prices", charts=0)
        self.assertEqual(self.app.get("download_button")[0].proto.label, "Download regional analysis · India")
        self.app.selectbox(key="region").select("Andhra Pradesh").run()
        self.assertEqual(self.app.get("download_button")[0].proto.label, "Download regional analysis · Andhra Pradesh")

    def test_budget_settings_survive_navigation(self):
        self.navigate("Budget")
        self.check_view("980 of 1,000")
        self.assertEqual(len(self.app.get("download_button")), 2)
        self.app.number_input[1].set_value(0).run()
        self.app.radio[0].set_value("High growth").run()
        self.check_view("0 of 1,093")
        self.app.selectbox[-1].set_value(1).run()
        self.check_view("0 of 1,030")
        self.app.number_input[2].set_value(10).run()
        self.check_view("0 of 1,100")
        self.navigate("Methods")
        self.navigate("Budget")
        self.check_view("0 of 1,000")
        self.app.number_input[1].set_value(60).run()
        self.check_view("1,000 of 1,000")
