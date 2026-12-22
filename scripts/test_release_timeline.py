"""Run with: python3 -m unittest discover scripts"""

import unittest
from datetime import datetime, timezone

from release_timeline import END, START, render, replace_section

NOW = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)


def release(repo, tag, published, draft=False, pre=False):
    return {"repo": repo, "tagName": tag, "url": f"https://x/{repo}/{tag}", "publishedAt": published,
            "isDraft": draft, "isPrerelease": pre}


class Timeline(unittest.TestCase):
    def test_newest_day_first_grouped_by_project_without_empty_days(self):
        out = render([
            release("feedrico", "v0.6.0", "2026-12-11T10:00:00Z"),
            release("clubpub", "v0.3.0", "2026-12-21T10:00:00Z"),
            release("clubpub", "v0.4.0", "2026-12-21T19:00:00Z"),
            release("primico", "v4.12.0", "2026-12-21T12:00:00Z"),
        ], NOW)
        self.assertEqual(out.splitlines()[2:], [
            "| 21 Dec 2026 | **ClubPub** [0.4.0](https://x/clubpub/v0.4.0), [0.3.0](https://x/clubpub/v0.3.0)"
            " · **Primico** [4.12.0](https://x/primico/v4.12.0) |",
            "| 11 Dec 2026 | **Feedrico** [0.6.0](https://x/feedrico/v0.6.0) |",
        ])

    def test_leaves_out_drafts_and_old_releases_and_marks_prereleases(self):
        out = render([
            release("a", "v1", "2026-11-20T10:00:00Z"),
            release("b", "v2", None, draft=True),
            release("c", "v3", "2026-12-20T10:00:00Z", pre=True),
        ], NOW)
        self.assertEqual(out.splitlines()[2:], ["| 20 Dec 2026 | **C** [3](https://x/c/v3) (pre-release) |"])

    def test_uses_the_german_date(self):
        self.assertIn("| 21 Dec 2026 |", render([release("a", "v1", "2026-12-20T23:30:00Z")], NOW))

    def test_says_so_when_nothing_was_released(self):
        self.assertEqual(render([], NOW), "No releases in the last 30 days.")

    def test_replaces_only_the_section_and_is_repeatable(self):
        once = replace_section(f"a\n{START}\nold\n{END}\nb\n", "new")
        self.assertEqual(once, f"a\n{START}\n\nnew\n\n{END}\nb\n")
        self.assertEqual(replace_section(once, "new"), once)
        with self.assertRaises(SystemExit):
            replace_section("no markers", "new")


if __name__ == "__main__":
    unittest.main()
