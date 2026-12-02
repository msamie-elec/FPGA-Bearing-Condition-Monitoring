import unittest
from bearing.axi_application import program, compare
class Board:
    def __init__(self): self.w=[]
    def ping(self): pass
    def write(self,*args): self.w.append(args)
    def read(self,a): return {0x4c:0x00140001,0x48:0x42434d32,0x40:0x02081008,0x44:0x300,0x20:0x001a0110,4:8}[a]
    def infer(self,q): return (0,0),0,100
class ApplicationTest(unittest.TestCase):
    def model(self): return dict(shift=4,weights=[[[0]*i for _ in range(o)] for i,o in [(8,16),(16,8),(8,2)]],biases=[[0]*o for o in [16,8,2]],feature_center=[0]*8,feature_scale=[1]*8)
    def test_program(self):
        b=Board();program(b,self.model());self.assertEqual(len(b.w),601);self.assertEqual(b.w[-1],(0x34,1));self.assertEqual(len({v for a,v,*_ in b.w if a==0x24}),272)
    def test_compare(self): self.assertTrue(compare(Board(),[0]*8,self.model())['match'])

class DynamicTest(unittest.TestCase):
    def test_24_inputs(self):
        class DynamicBoard(Board):
            def read(self,a):
                if a==0x20:return (26<<16)|528
                if a in (0x40,0x44):return next(v for k,v,*_ in self.w if k==a)
                return super().read(a)
        b=DynamicBoard(); dims=[24,16,8,2]
        m=dict(input_size=24,layer_sizes=dims[1:],shift=4,weights=[[[0]*i for _ in range(o)] for i,o in zip(dims,dims[1:])],biases=[[0]*o for o in dims[1:]])
        program(b,m); self.assertEqual(len([w for w in b.w if w[0]==0x28]),528)
