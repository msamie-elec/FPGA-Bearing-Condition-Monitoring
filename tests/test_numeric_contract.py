import unittest
from bearing.train_export import fixed_infer
from bearing.optimise import predict
import numpy as np

class NumericContractTests(unittest.TestCase):
    def test_positive_int32_overflow_wraps_before_saturation(self):
        self.assertEqual(fixed_infer([127], [[[127], [0]]], [[2147483647, 0]], 0), ([-128, 0], 1))
    def test_negative_int32_overflow_wraps_before_shift(self):
        self.assertEqual(fixed_infer([-128], [[[127], [0]]], [[-2147483648, 0]], 4), ([127, 0], 0))
    def test_vectorized_predict_preserves_wrap(self):
        x=np.array([[127], [-128]])
        w=[[[127], [0]]]; b=[[2147483647, 0]]
        self.assertEqual(predict(x,w,b,0).tolist(),[fixed_infer(row,w,b,0)[1] for row in x])
    def test_negative_tie_chooses_first(self):
        self.assertEqual(fixed_infer([0], [[[0], [0]]], [[-5,-5]], 0), ([-5,-5],0))
