import unittest
import numpy as np
from bearing.advanced_features import NAMES,extract
from bearing.features import extract_features
class Advanced(unittest.TestCase):
 def test_bank(self):
  t=np.arange(8192)/64000; v=np.sin(2*np.pi*2000*t); c=np.sin(2*np.pi*500*t); x=extract(v,c,64000)
  self.assertEqual(len(x),24); self.assertEqual(len(set(NAMES)),24); np.testing.assert_allclose(x[:8],extract_features(v,c,64000)); self.assertGreater(x[NAMES.index('vibration_band_1_4k')],.99)
 def test_zero(self):
  self.assertTrue(np.isfinite(extract(np.zeros(8192),np.zeros(8192),64000)).all())
