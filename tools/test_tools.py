import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestAtlasData(unittest.TestCase):
    def test_places_schema_and_counts(self) -> None:
        places = json.loads((ROOT / "data" / "places.json").read_text(encoding="utf-8"))
        self.assertEqual(len(places), 82)
        self.assertEqual(sum(1 for p in places if p["scope"] == "china"), 34)
        self.assertEqual(sum(1 for p in places if p["scope"] == "world"), 48)
        for p in places:
            for k in (
                "id",
                "code",
                "name",
                "en",
                "landmark",
                "food",
                "greeting",
                "age3",
                "age4",
                "age5",
                "safety",
                "quiz",
            ):
                self.assertTrue(p.get(k), f"Missing {k} in {p.get('id')}")
            self.assertEqual(len(p["quiz"]["options"]), 3)


if __name__ == "__main__":
    unittest.main()
