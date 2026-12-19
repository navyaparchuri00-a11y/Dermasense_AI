import numpy as np
from django.test import SimpleTestCase

from scanner.services.input_guard import assess_confidence, crop_black_bars


class ConfidenceGuardTests(SimpleTestCase):
    def test_confident_prediction_is_reliable(self):
        probs = {"A": 0.90, "B": 0.04, "C": 0.03, "D": 0.02, "E": 0.01}
        ok, details = assess_confidence(probs)
        self.assertTrue(ok)
        self.assertGreater(details["margin"], 0.3)

    def test_flat_distribution_is_rejected(self):
        probs = {c: 0.1 for c in "ABCDEFGHIJ"}
        ok, _ = assess_confidence(probs)
        self.assertFalse(ok)

    def test_low_margin_is_rejected(self):
        probs = {"A": 0.45, "B": 0.40, "C": 0.10, "D": 0.05}
        ok, _ = assess_confidence(probs)
        self.assertFalse(ok)


class CropBarsTests(SimpleTestCase):
    def test_black_side_bars_removed(self):
        img = np.zeros((100, 200, 3), dtype=np.uint8)
        img[:, 50:150] = 180  # bright content in the middle
        cropped = crop_black_bars(img)
        self.assertEqual(cropped.shape[1], 100)
        self.assertEqual(cropped.shape[0], 100)

    def test_all_black_image_unchanged(self):
        img = np.zeros((50, 50, 3), dtype=np.uint8)
        self.assertEqual(crop_black_bars(img).shape, img.shape)