"""Run with python -m unittest discover -s tests after installing the importer dependencies."""
import unittest
from lxml import html
from scripts.import_results import dates, event_for, read_results


class ImportTest(unittest.TestCase):
    def test_dates_are_utc_calendar_days(self):
        self.assertEqual(dates("Dates 3-4 July 2026", 2026), ("2026-07-03", "2026-07-04"))
        self.assertEqual(dates("February 28–March 1", 2026), ("2026-02-28", "2026-03-01"))
        self.assertEqual(dates("September 13, 2026", 2026), ("2026-09-13", "2026-09-13"))
        with self.assertRaises(ValueError):
            dates("September", 2026)

    def test_rounds_and_gender(self):
        title = "2026_Test_Meet_–_Women's_1500_metres"
        self.assertEqual(event_for(title, "Final", ""), ("female", "1500 Metres"))
        self.assertIsNone(event_for(title, "Semi-finals", ""))
        self.assertIsNone(event_for("2026_Test_Marathon", "Wheelchair Men", "Top ten"))
        self.assertIsNone(event_for("2026_Meet", "Men", "4 × 400 m relay"))

    def test_results_with_medals_ties_and_missing_marks(self):
        table = html.fromstring("""
          <table><tr><th>Rank</th><th>Athlete</th><th>Nation</th><th>Time</th></tr>
          <tr><td><img alt="1st place, gold medalist(s)"/></td><td>A One</td><td>Kenya</td><td>3:40.00</td></tr>
          <tr><td rowspan="2">2</td><td>B Two</td><td>France</td><td>3:41.00 PB</td></tr>
          <tr><td>C Three</td><td>Japan</td><td>3:41.00</td></tr>
          <tr><td>4</td><td>D Four</td><td>Kenya</td><td>DNF</td></tr></table>""")
        self.assertEqual(read_results(table), [
            [1, "A One", "KEN", "3:40.00"],
            [2, "B Two", "FRA", "3:41.00"],
            [2, "C Three", "JPN", "3:41.00"],
        ])

    def test_qualification_group_under_final_heading_is_ignored(self):
        table = html.fromstring("""
          <table><tr><th>Place</th><th>Group</th><th>Athlete</th><th>Nation</th><th>Result</th></tr>
          <tr><td>1</td><td>A</td><td>A One</td><td>Kenya</td><td>7.74</td></tr></table>""")
        self.assertEqual(read_results(table), [])
