import unittest
import numpy as np
from bearing.optimise import predict
from bearing.train_export import fixed_predict
from bearing.model_io import read_model
from bearing.axi_application import program
import tempfile,json
from pathlib import Path
from bearing.features import FEATURE_NAMES
class OptimiseTest(unittest.TestCase):
 def test_integer_parity(self):
  r=np.random.default_rng(42); q=r.integers(-128,128,(200,8)); w=[r.integers(-128,128,(4,8)).tolist(),r.integers(-128,128,(2,4)).tolist()]; b=[[1,-2,3,-4],[5,-6]]
  for s in (4,5,6): np.testing.assert_array_equal(predict(q,w,b,s),fixed_predict(q,w,b,s))
 def test_dynamic_model(self):
  m=dict(format='fpga-bearing-int8-v1',input_size=8,layer_sizes=[4,2],feature_names=list(FEATURE_NAMES),shift=4,weights=[[[0]*8]*4,[[0]*4]*2],biases=[[0]*4,[0]*2],feature_center=[0]*8,feature_scale=[1]*8)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'m.json';p.write_text(json.dumps(m));self.assertEqual(read_model(p)['layer_sizes'],[4,2])
