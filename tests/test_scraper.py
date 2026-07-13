import unittest
from scraper.scraper import parse_sveltekit_data
from scraper.cli import extract_course_id

class TestScraper(unittest.TestCase):
    def test_extract_course_id(self):
        self.assertEqual(extract_course_id("106106182"), "106106182")
        self.assertEqual(extract_course_id("https://nptel.ac.in/courses/106106182"), "106106182")
        self.assertEqual(extract_course_id("https://nptel.ac.in/courses/106106852/"), "106106852")
        with self.assertRaises(ValueError):
            extract_course_id("invalid-url")

    def test_parse_sveltekit_data(self):
        # Mock SvelteKit serialized devalue format
        mock_data = {
            "type": "data",
            "nodes": [
                None,
                {
                    "type": "data",
                    "data": [
                        {"courseOutline": 1},
                        {
                            "title": 2,
                            "professor": 3,
                            "units": 4
                        },
                        "Introduction to IR",
                        "Prof. Dwaipayan Roy",
                        [5],
                        {
                            "id": 6,
                            "name": 7,
                            "lessons": 8
                        },
                        1,
                        "Week 1",
                        [9],
                        {
                            "id": 6,
                            "name": 10,
                            "youtube_id": 11
                        },
                        "Lesson 1",
                        "8Mf_Ko2zAns"
                    ]
                }
            ]
        }
        
        outline = parse_sveltekit_data(mock_data)
        self.assertIsNotNone(outline)
        self.assertEqual(outline["title"], "Introduction to IR")
        self.assertEqual(outline["professor"], "Prof. Dwaipayan Roy")
        self.assertEqual(len(outline["units"]), 1)
        
        unit = outline["units"][0]
        self.assertEqual(unit["id"], 1)
        self.assertEqual(unit["name"], "Week 1")
        self.assertEqual(len(unit["lessons"]), 1)
        
        lesson = unit["lessons"][0]
        self.assertEqual(lesson["id"], 1)
        self.assertEqual(lesson["name"], "Lesson 1")
        self.assertEqual(lesson["youtube_id"], "8Mf_Ko2zAns")

if __name__ == "__main__":
    unittest.main()
