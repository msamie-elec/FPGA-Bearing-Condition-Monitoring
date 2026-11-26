import unittest
from dataclasses import replace

import numpy as np

from bearing.analysis import amplitude_spectrum, analyze_signals, analyze_simulation
from bearing.features import FEATURE_NAMES
from bearing.simulator import BearingConfig, CONDITIONS, frequencies, generate


class BearingAnalysisTests(unittest.TestCase):
    def test_sine_frequency_and_amplitude(self):
        fs = 64000
        x = 2.5 * np.sin(2*np.pi*1000*np.arange(fs)/fs) + 11
        hz, amp = amplitude_spectrum(x, fs)
        self.assertEqual(hz[np.argmax(amp)], 1000)
        self.assertAlmostEqual(float(amp.max()), 2.5, places=6)
        self.assertLess(amp[0], 1e-10)

    def test_all_modes_have_reproducible_signals_and_explicit_provenance(self):
        for mode in CONDITIONS:
            cfg = BearingConfig(condition=mode, duration=0.1)
            a, b = analyze_simulation(cfg), analyze_simulation(cfg)
            np.testing.assert_array_equal(a.vibration, b.vibration)
            np.testing.assert_array_equal(a.current, b.current)
            self.assertEqual(a.provenance['kind'], 'synthetic')
            self.assertIsNone(a.provenance['ground_truth'])
            self.assertEqual(tuple(a.feature_dict()), FEATURE_NAMES)
            self.assertTrue(np.isfinite(a.features).all())
            self.assertEqual(len(a.time), 6400)
            self.assertEqual(len(a.frequency_hz), 3201)

    def test_load_scales_both_noise_free_signals(self):
        cfg = BearingConfig(condition='outer', noise=0, duration=0.1)
        _, v, c = generate(cfg)
        _, v2, c2 = generate(replace(cfg, load=2))
        np.testing.assert_allclose(v2, 2*v)
        np.testing.assert_allclose(c2, 2*c)

    def test_rotational_frequencies_scale_with_speed(self):
        f1 = frequencies(BearingConfig(rpm=900))
        f2 = frequencies(BearingConfig(rpm=1800))
        for name in CONDITIONS:
            self.assertAlmostEqual(f2[name], 2*f1[name])

    def test_noise_seed_changes_noise_not_time(self):
        a = generate(BearingConfig(duration=0.1, seed=10))
        b = generate(BearingConfig(duration=0.1, seed=11))
        np.testing.assert_array_equal(a[0], b[0])
        self.assertFalse(np.array_equal(a[1], b[1]))
        self.assertFalse(np.array_equal(a[2], b[2]))

    def test_all_zero_severity_modes_equal_healthy(self):
        cfg = BearingConfig(duration=0.1)
        baseline = generate(cfg)
        for mode in CONDITIONS:
            actual = generate(replace(cfg, condition=mode, severity=0))
            np.testing.assert_array_equal(actual[1], baseline[1])
            np.testing.assert_array_equal(actual[2], baseline[2])

    def test_invalid_parameters_and_misaligned_data_rejected(self):
        for params in ({'condition':'unknown'}, {'noise':float('nan')},
                       {'rpm':float('inf')}, {'elements':3.5}, {'seed':-1},
                       {'ball_impact_multiplier':3}, {'diameter_ratio':1e-9},
                       {'resonance_frequency':16000}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                generate(replace(BearingConfig(), **params))
        with self.assertRaises(ValueError):
            analyze_signals(np.zeros(32), np.zeros(33), 64000, provenance={})
        with self.assertRaises(ValueError):
            amplitude_spectrum(np.ones(2), 64000)


if __name__ == '__main__':
    unittest.main()
