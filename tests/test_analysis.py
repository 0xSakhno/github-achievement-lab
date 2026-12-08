import copy
import unittest

from repo_audit import analyze


def repository(name="alice/tool", stars=0, **overrides):
    return dict(full_name=name, stargazers_count=stars, fork=False,
                archived=False, private=False, description="Useful tool", **overrides)


class AnalysisTests(unittest.TestCase):
    def test_star_boundaries(self):
        for stars, milestone, remaining in [(0, 16, 16), (15, 16, 1),
                (16, 128, 112), (128, 512, 384), (512, 4096, 3584),
                (4096, None, None)]:
            with self.subTest(stars=stars):
                row = analyze([repository(stars=stars)])["repositories"][0]
                self.assertEqual((row["next_star_milestone"], row["stars_needed"]),
                                 (milestone, remaining))

    def test_pagination_owner_filter_sorting_and_immutability(self):
        data = [[repository("Alice/z", 1)], [repository("bob/x", 99),
                 repository("alice/a", 3)]]
        before = copy.deepcopy(data)
        result = analyze(data, "ALICE")
        self.assertEqual(result["repository_count"], 2)
        self.assertEqual([r["full_name"] for r in result["repositories"]],
                         ["alice/a", "Alice/z"])
        self.assertEqual(data, before)

    def test_findings_and_visibility(self):
        repo = repository()
        repo.update(description="  ", archived=True, private=True, fork=True)
        row = analyze([repo])["repositories"][0]
        self.assertEqual(row["findings"], ["missing-description", "archived"])
        self.assertTrue(row["private"])
        self.assertTrue(row["fork"])

    def test_invalid_values_fail_with_actionable_errors(self):
        for field, value in [("full_name", "bad"), ("full_name", "/bad"),
                ("stargazers_count", -1), ("stargazers_count", True),
                ("fork", "false"), ("private", None), ("description", 42)]:
            with self.subTest(field=field, value=value):
                repo = repository()
                repo[field] = value
                with self.assertRaisesRegex(ValueError, field):
                    analyze([repo])
        for data in [{}, [None], [[[]]]]:
            with self.assertRaises(ValueError):
                analyze(data)

    def test_duplicates_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze([repository("Alice/tool"), repository("alice/Tool")])

    def test_empty_snapshot(self):
        self.assertEqual(analyze([]), {"repository_count": 0, "repositories": []})


if __name__ == "__main__":
    unittest.main()
