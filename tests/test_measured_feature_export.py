import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scipy.io import savemat
from bearing.measured_features import export
from bearing.measured import read_recording,replay_window
from bearing.features import FEATURE_NAMES

class ExportTest(unittest.TestCase):
    def test_nonuniform_axis_matches_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); raw=root/'raw'; raw.mkdir()
            t=np.arange(17000)/64000; t[1:-1]+=1e-6*np.sin(np.arange(1,len(t)-1))
            p=raw/'N15_M07_F10_K001_1.mat'
            savemat(p,{'measurement':{'X':[{'Raster':'r','Data':t},{'Raster':'r','Data':t}], 'Y':[{'Name':n,'Data':np.sin(2*np.pi*f*t),'XIndex':2,'DownSampling':1,'Raster':'r'} for n,f in [('vibration_1',1000),('phase_current_1',8000)]]}})
            labels=Path('bearing/paderborn_labels_official.csv'); out=root/'f.csv'
            self.assertEqual(export(raw,out,labels),2)
            with out.open() as h: rows=list(csv.DictReader(h))
            for row in rows:
                a=replay_window(read_recording(p,labels),start=int(row['window_start_sample']))
                np.testing.assert_allclose([float(row[k]) for k in FEATURE_NAMES],a.features)
                self.assertEqual(row['source_sha256'],a.provenance['sha256'])
