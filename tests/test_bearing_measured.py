"""Schema fixtures exercise validation; they are not real diagnostic datasets."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import savemat

from bearing.measured import read_recording, replay_window


class MeasuredReaderTests(unittest.TestCase):
    def fixture(self, root, mismatch=False, reverse=False):
        n = 8192
        t = np.arange(n)/64000
        if reverse:
            t[1] = -1
        axes = [{'Raster':'HostService', 'Data':t}, {'Raster':'HostService', 'Data':t}]
        signal = np.sin(2*np.pi*1000*np.arange(n)/64000)
        channels = [{'Name':name, 'Data':signal, 'XIndex':index, 'DownSampling':1,
                     'Raster':'HostService','Unit':np.array([])}
                    for name,index in [('vibration_1',1),('phase_current_1',2 if mismatch else 1)]]
        p = Path(root)/'N15_M07_F10_K001_1.mat'
        savemat(p, {'measurement':{'X':axes,'Y':channels}})
        return p

    def test_shared_axis_and_explicit_units_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = read_recording(self.fixture(tmp))
            self.assertEqual(record.provenance['ground_truth'], 0)
            self.assertEqual(record.provenance['bearing_id'], 'K001')
            self.assertEqual(record.provenance['units']['current'], 'unverified source units')
            self.assertEqual(record.provenance['samples'], 8192)
            window = replay_window(record, samples=4096)
            self.assertTrue(np.isfinite(window.features).all())
            self.assertIn('interpolation',window.provenance['preprocessing'])

    def test_mismatch_and_nonmonotonic_axis_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for kwargs in ({'mismatch':True},{'reverse':True}):
                with self.assertRaises(ValueError):
                    read_recording(self.fixture(tmp, **kwargs))

    def test_replay_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            record = read_recording(self.fixture(tmp))
            for kwargs in ({'start':-1},{'samples':9000},{'sample_rate_hz':1000}):
                with self.assertRaises(ValueError):
                    replay_window(record, **kwargs)


if __name__ == '__main__':
    unittest.main()
