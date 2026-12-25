# -*- coding: utf-8 -*-
import unittest
from publishing import audience, post_input
from build_panel import group_stats


class PublishingTests(unittest.TestCase):
    def test_trial(self):
        p = post_input("channel", "caption", "asset", "future", "deneme")
        self.assertEqual(
            p["metadata"]["instagram"]["trialReelGraduationStrategy"], "manual"
        )
        self.assertFalse(p["metadata"]["instagram"]["shouldShareToFeed"])

    def test_public(self):
        p = post_input("channel", "caption", "asset", "future", "acik")
        self.assertNotIn("trialReelGraduationStrategy", p["metadata"]["instagram"])
        self.assertTrue(p["metadata"]["instagram"]["shouldShareToFeed"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            post_input("", "", "", "", "mix")

    def test_unknown_is_not_public(self):
        self.assertEqual(audience({"id": "x", "text": "same headline"}), "bilinmiyor")
        self.assertEqual(
            audience({"metadata": {"trialReelGraduationStrategy": "manual"}}), "deneme"
        )
        self.assertEqual(audience({}, recorded="acik"), "acik")

    def test_missing_metric_denominator(self):
        result = group_stats(
            [
                {
                    "id": "a",
                    "headline": "a",
                    "sentAt": "date",
                    "status": "tuttu",
                    "views": 600,
                },
                {
                    "id": "b",
                    "headline": "b",
                    "sentAt": "date",
                    "status": "veri-yok",
                    "views": None,
                },
            ]
        )
        self.assertEqual(result["published"], 2)
        self.assertEqual(result["measured"], 1)
        self.assertEqual(result["holdRate"], 1)


if __name__ == "__main__":
    unittest.main()
