import unittest
from bearing import performance as p
class Test(unittest.TestCase):
 def test_live(self):
  t=p.new_session();m=dict(mode='Recorded',recording={'ground_truth':1,'sha256':'a'},clock_hz=100000000)
  for i in range(31):
   v=[0,0 if i<6 else 1 if i<23 else 2];p.publish(t,dict(reference=v,fpga=v,cycles=68),m)
  s=p.summarize(p.SESSIONS[t]['experiments']['EXP-001']['rows']);self.assertEqual(s['matrix'],[[0,0,0],[0,25,6]]);self.assertEqual(s['agreement'],1);self.assertEqual(s['latency'],680);self.assertEqual(s['accuracy'],25/31);self.assertIsNone(s['specificity']);self.assertEqual(s['mae'],0)
  p.boundary(t);p.publish(t,dict(reference=[1,0],fpga=[0,1],cycles=68),m);self.assertEqual(len(p.SESSIONS[t]['experiments']),2)
  p.publish(t,dict(reference=[1,0],fpga=None),dict(mode='Manual'));self.assertEqual(len(p.SESSIONS[t]['experiments']),3)
 def test_empty(self): self.assertIsNone(p.summarize([])['agreement'])
 def test_quant(self):
  s=p.summarize([dict(reference=[0,127],fpga=[0,126],metadata=dict(quantization_error=[.1,.2],int8_inputs=[127,0],input_clipped=1,output_clipped=1,activations=[[0,127]]))]);self.assertEqual(s['input_clip'],.5);self.assertEqual(s['mae'],.5);self.assertEqual(s['mismatches'],1)
if __name__=='__main__':unittest.main()
