from datetime import date, timedelta
from pathlib import Path
import unittest
from profile_activity import Calendar, from_github_response, from_public_html, read_fixture, day_position


class ParserTests(unittest.TestCase):
    def make_response(self, start, days=366):
        levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
        records = []
        for i in range(days):
            stamp = start + timedelta(days=i)
            count = i % 5
            records.append({"date": stamp.isoformat(), "weekday": (stamp.weekday()+1)%7, "contributionCount": count, "contributionLevel": levels[count]})
        total = sum(x["contributionCount"] for x in records)
        calendar = {"totalContributions": total, "weeks": [{"contributionDays": records[i:i+7]} for i in range(0, days, 7)]}
        return {"data":{"user":{"contributionsCollection":{"contributionCalendar":calendar}}}}

    def test_valid_rolling_year(self):
        start = date(2026,1,3)
        c = from_github_response(self.make_response(start), start, start+timedelta(days=365))
        self.assertEqual(len(c.levels), 366)
        self.assertEqual(c.levels[start + timedelta(days=4)], 4)
        # Saturday start + Sunday end produces 54 weekly columns.
        sunday = start - timedelta(days=(start.weekday()+1)%7)
        columns = (c.end-sunday).days//7+1
        self.assertEqual(columns,54)
        x,y,w = day_position(c.end,sunday,columns)
        self.assertLess(x+w,846)
        self.assertEqual(y,65)

    def test_graphql_partial_failure(self):
        start = date(2026,1,3)
        p = self.make_response(start)
        p["errors"]=[{"message":"API failed"}]
        with self.assertRaises(ValueError):
            from_github_response(p,start,start+timedelta(days=365))

    def test_missing_date_rejected(self):
        start = date(2026,1,3)
        with self.assertRaises(ValueError):
            from_github_response(self.make_response(start,365),start,start+timedelta(days=365))

    def public_html(self, start, days=366):
        parts = []
        total = 0
        for i in range(days):
            day = start + timedelta(days=i)
            count = i % 5
            total += count
            key = f"contribution-day-component-{i}"
            info = f"{count} contributions on a date." if count else "No contributions on a date."
            parts.extend([f'<td data-date="{day}" data-level="{count}" id="{key}"></td>', f'<tool-tip for="{key}">{info}</tool-tip>'])
        return f'<h2 id="js-contribution-activity-description">{total:,} contributions in the last year</h2>' + "".join(parts)

    def test_public_html_parser_with_padded_week(self):
        start = date(2026,1,3)
        raw = self.public_html(start-timedelta(days=1),367)
        c = from_public_html(raw,start,start+timedelta(days=365))
        self.assertEqual(len(c.levels),366)
        self.assertEqual(c.total,sum(i%5 for i in range(1,367)))
        self.assertEqual(c.levels[start],1)

    def test_public_html_missing_dates(self):
        start = date(2026,1,3)
        with self.assertRaises(ValueError):
            from_public_html(self.public_html(start,365),start,start+timedelta(days=365))

    def test_fixture_actual_snapshot(self):
        c=read_fixture(Path(__file__).parent/"fixtures/contribution-calendar.json")
        self.assertEqual(len(c.levels),366)
        self.assertEqual(c.total,1699)
        self.assertEqual(c.start,date(2025,12,28))
        self.assertEqual(c.end,date(2026,12,28))


if __name__ == "__main__":
    unittest.main()
