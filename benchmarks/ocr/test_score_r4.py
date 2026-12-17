"""Synthetic negative controls only. No PDF/OCR required."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from score_r4 import evaluate, iou, load_hashed


def region(kind, box, **fields):
    return dict(type=kind, bbox_pt=box, **fields)


def page(rows, **fields):
    return dict(page=1, width_pt=600, height_pt=800, regions=rows, **fields)


def ref(rows):
    return {"group":"test", "pages":[page(rows, source="text-layer")]}


def result(rows, **fields):
    return {"units":"pt-top-left", "pages":[page(rows, **fields)]}


class ScoringTest(unittest.TestCase):
    def test_order_not_hidden_by_good_CER(self):
        left = region("text", [10, 10, 200, 100], text="Điện trở 1,2 Ω")
        right = region("text", [310, 10, 500, 100], text="Vận tốc 3 m/s")
        score = evaluate(ref([left, right]), result([right, left], source="text-layer"))
        self.assertEqual(score["text_exact"]["correct"], 2)
        self.assertEqual(score["text_cer"]["edits"], 0)
        self.assertEqual(score["reading_order"]["pairs_correct"], 0)
        self.assertEqual(score["reading_order"]["all_positions_correct"], 0)
        self.assertEqual(score["page_source"]["correct"], 1)

    def test_grouping_paragraph_with_two_lines(self):
        expected = region("text", [10, 10, 220, 55], text="Điện trở")
        first = region("text", [10, 10, 110, 24], text="Điện")
        second = region("text", [10, 30, 90, 44], text="trở")
        score = evaluate(ref([expected]), result([first, second]))
        self.assertEqual(score["text_exact"]["correct"], 1)
        self.assertEqual(score["page_source"]["correct"], 0)

    def test_pending_region_is_not_a_prediction(self):
        line = region("text", [10, 10, 200, 50], text="abc")
        skipped = {**line, "status":"pending-ocr"}
        score = evaluate(ref([line]), result([skipped]))
        self.assertEqual(score["text_exact"]["correct"], 0)
        self.assertEqual(score["text_cer"]["edits"], 3)

    def test_hallucinated_line_charged_and_missing_page(self):
        reference = ref([region("text", [10, 10, 200, 50], text="abc")])
        pred = result([region("text", [210, 210, 280, 230], text="xyz")])
        extra = evaluate(reference, pred)
        self.assertEqual(extra["unmatched_text_outputs"], 1)
        self.assertEqual(extra["text_cer"]["edits"], 6)
        missing = evaluate(reference, {"units":"pt-top-left","pages":[]})
        self.assertEqual(missing["text_cer"]["edits"], 3)
        self.assertEqual(missing["page_source"]["pct"], 0)

    def test_iou_threshold_one_to_one_and_meaning(self):
        target = region("formula", [0, 0, 100, 10], latex=r"-\sin x")
        x = region("formula", [0, 0, 50, 10], latex=r"\sin x")
        near = region("formula", [0, 0, 49, 10], latex=r"-\sin x")
        self.assertEqual(iou(target["bbox_pt"], x["bbox_pt"]), .5)
        score = evaluate(ref([target]), result([near, x]), {
            "1:1":{"changes_meaning":True, "reason":"Mất dấu âm.", "categories":["dấu"]}
        })
        self.assertEqual(score["formula_detection"]["precision"]["pct"], 50)
        self.assertEqual(score["formula_detection"]["recall"]["pct"], 100)
        self.assertEqual(score["formula_meaning_review"]["confirmed_changes"], 1)
        self.assertEqual(score["formula_token_exact"]["correct"], 0)

    def test_missing_equations_do_not_become_confirmed_meaning_errors(self):
        target = region("formula", [0, 0, 100, 10], latex=r"-x")
        score = evaluate(ref([target]), result([]))
        self.assertEqual(score["formula_detection"]["recall"]["correct"], 0)
        self.assertEqual(score["formula_meaning_review"]["confirmed_changes"], 0)
        self.assertEqual(score["formula_raw_outputs"], 0)

    def test_only_one_candidate_per_region(self):
        a = region("formula", [0, 0, 100, 10], latex="x")
        b = region("formula", [100, 0, 200, 10], latex="y")
        both = region("formula", [0, 0, 200, 10], latex="x")
        score = evaluate(ref([a,b]), result([both]))
        self.assertEqual(score["formula_detection"]["recall"]["pct"], 50)

    def test_wilson_undefined_without_cases(self):
        score = evaluate(ref([]), result([]))
        self.assertIsNone(score["text_exact"]["wilson95_pct"])
        self.assertIsNone(score["formula_detection"]["precision"]["pct"])

    def test_same_prediction_cannot_adopt_unrelated_manual_decision(self):
        a = region("formula", [0, 0, 100, 10], latex="x")
        with self.assertRaises(ValueError):
            evaluate(ref([a]), result([a]), {
                "1:1":{"changes_meaning":True, "reason":"Sai", "categories":["dấu"]}
            })

    def test_duplicate_json_key_is_rejected(self):
        with TemporaryDirectory() as name:
            p = Path(name) / "duplicate.json"
            p.write_text('{"pages":[],"pages":[]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                load_hashed(p)

    def test_reject_page_geometry_mismatch(self):
        line = region("text", [0, 0, 100, 10], text="x")
        actual = result([line])
        actual["pages"][0]["width_pt"] = 300
        with self.assertRaises(ValueError):
            evaluate(ref([line]), actual)


if __name__ == "__main__":
    unittest.main()
