"""
Unit tests for Swinging Door Trending (SDT) lossy compression algorithm.
"""

import unittest
import math
import random
from bisect import bisect_right
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "bindings" / "python"))

from pygantry import GantryEngineError, SDTCompressor


class TestSDTCompression(unittest.TestCase):

    def test_bad_deviation_is_rejected(self):
        for value in (float("nan"), float("inf"), 0.0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                SDTCompressor(deviation=value)

    def test_invalid_samples_are_rejected(self):
        compressor = SDTCompressor()
        for timestamps, values in (
            ([0.0, 0.0, 1.0], [1.0, 2.0, 3.0]),
            ([0.0, 2.0, 1.0], [1.0, 2.0, 3.0]),
            ([float("inf")], [1.0]),
            ([0.0], [float("nan")]),
        ):
            with self.subTest(timestamps=timestamps, values=values), self.assertRaises(GantryEngineError):
                compressor.compress(timestamps, values)

    def test_sdt_flat_signal(self):
        compressor = SDTCompressor(deviation=0.5)
        n = 100
        ts = [float(i) * 0.1 for i in range(n)]
        val = [25.0 + 0.05 * math.sin(i) for i in range(n)]

        c_ts, c_val = compressor.compress(ts, val)
        # For a flat signal within deviation, only start and end points should be retained
        self.assertLessEqual(len(c_ts), 4)
        ratio = SDTCompressor.compression_ratio(len(ts), len(c_ts))
        self.assertGreaterEqual(ratio, 95.0)

    def test_sdt_linear_ramp(self):
        compressor = SDTCompressor(deviation=0.1)
        n = 100
        ts = [float(i) for i in range(n)]
        val = [10.0 + 2.0 * float(i) for i in range(n)]

        c_ts, c_val = compressor.compress(ts, val)
        # Linear slope has zero curvature, only endpoints needed
        self.assertLessEqual(len(c_ts), 4)

    def test_retained_endpoints_respect_the_reconstruction_bound(self):
        # A feasible slope exists, but the segment through the actual final
        # sample has slope 1.25 and misses the middle sample by more than 1.
        compressor = SDTCompressor(deviation=1.0)
        for sign in (1.0, -1.0):
            with self.subTest(sign=sign):
                timestamps = [0.0, 1.0, 2.0]
                values = [0.0, 0.0, 2.5 * sign]
                retained_t, retained_v = compressor.compress(timestamps, values)
                self.assertEqual(retained_t, timestamps)
                self.assertEqual(retained_v, values)

    def test_reconstructed_samples_stay_within_deviation_on_irregular_times(self):
        rng = random.Random(2026)
        for deviation in (0.25, 1.0, 3.0):
            compressor = SDTCompressor(deviation=deviation)
            for case in range(20):
                with self.subTest(deviation=deviation, case=case):
                    times = [0.0]
                    for _ in range(29):
                        times.append(times[-1] + rng.uniform(0.01, 2.0))
                    samples = [rng.uniform(-5.0, 5.0) for _ in times]
                    kept_t, kept_v = compressor.compress(times, samples)
                    self.assertEqual((kept_t[0], kept_t[-1]), (times[0], times[-1]))
                    for t, value in zip(times, samples):
                        next_i = min(bisect_right(kept_t, t), len(kept_t) - 1)
                        prev_i = next_i - 1
                        proportion = (t - kept_t[prev_i]) / (kept_t[next_i] - kept_t[prev_i])
                        rebuilt = kept_v[prev_i] + proportion * (kept_v[next_i] - kept_v[prev_i])
                        self.assertLessEqual(abs(rebuilt - value), deviation + 1e-12)

    def test_sdt_step_change(self):
        compressor = SDTCompressor(deviation=0.2)
        n = 50
        ts = [float(i) for i in range(n)]
        val = [10.0 if i < 25 else 50.0 for i in range(n)]

        c_ts, c_val = compressor.compress(ts, val)
        # Step change must capture the inflection point
        self.assertGreaterEqual(len(c_ts), 3)
        self.assertTrue(any(abs(v - 50.0) < 0.1 for v in c_val))
        self.assertTrue(any(abs(v - 10.0) < 0.1 for v in c_val))


if __name__ == "__main__":
    unittest.main()
