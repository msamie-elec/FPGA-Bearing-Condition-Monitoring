import unittest
from dataclasses import replace
import numpy as np
from bearing.simulator import BearingConfig, frequencies, generate
from bearing.features import extract_features

class SimulatorTests(unittest.TestCase):
    def test_frequencies(self):
        f=frequencies(BearingConfig())
        self.assertAlmostEqual(f["outer"],80)
        self.assertAlmostEqual(f["inner"],120)
        self.assertAlmostEqual(f["ball"],60)
        self.assertAlmostEqual(f["cage"],10)
    def test_reproducible_and_features(self):
        for mode in ("healthy","outer","inner","ball","cage"):
            c=BearingConfig(condition=mode)
            t,v,i=generate(c)
            self.assertEqual(len(t),64000)
            np.testing.assert_array_equal(v,generate(c)[1])
            self.assertTrue(np.isfinite(extract_features(v,i,c.sample_rate)).all())
    def test_zero_severity(self):
        c=BearingConfig()
        np.testing.assert_array_equal(generate(c)[1],generate(replace(c,condition="outer",severity=0))[1])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            generate(BearingConfig(sample_rate=1000))
