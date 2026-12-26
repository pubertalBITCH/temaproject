import unittest
from core.github_radar import format_radar_markdown, rank_github_items


class GitHubRadarTestCase(unittest.TestCase):
    def test_rank_filters_archived_and_low_stars(self):
        sample = [
            {"full_name": "a/archived", "stargazers_count": 900, "archived": True, "license": {"spdx_id": "MIT"}, "html_url": "https://github.com", "description": "old"},
            {"full_name": "b/tiny", "stargazers_count": 5, "archived": False, "license": {"spdx_id": "MIT"}, "html_url": "https://github.com", "description": "small"},
            {"full_name": "c/top", "stargazers_count": 250, "archived": False, "language": "Python", "license": {"spdx_id": "Apache-2.0"}, "html_url": "https://github.com", "description": "great lib"},
        ]
        hits = rank_github_items(sample, min_stars=20, limit=3)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].full_name, "c/top")
        md = format_radar_markdown("mcp server", hits)
        self.assertIn("c/top", md)
        self.assertIn("#radar", md)


if __name__ == "__main__":
    unittest.main()