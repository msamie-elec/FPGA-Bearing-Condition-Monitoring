"""Independent unit checks for group isolation, balance and integer semantics."""
import unittest
import numpy as np
from bearing.evaluate_grouped import (group_folds, sample_training, sample_weights,
    fixed_logits, scores, fit_candidate, CANDIDATES)

class GroupedEvaluationTests(unittest.TestCase):
    def test_nested_group_isolation_and_class_support(self):
        groups=np.repeat([f'G{i:02d}' for i in range(30)],5)
        y=np.repeat([0]*6+[1]*24,5)
        outer=group_folds(y,groups,np.arange(len(y)),3,71)
        seen=[]
        for pool,test in outer:
            self.assertFalse(set(groups[pool]) & set(groups[test]))
            self.assertEqual(len(set(groups[test][y[test]==0])),2)
            for train,val in group_folds(y,groups,pool,2,13):
                self.assertFalse(set(groups[train]) & set(groups[val]))
                self.assertFalse(set(groups[train]) & set(groups[test]))
                self.assertFalse(set(groups[val]) & set(groups[test]))
                self.assertEqual(set(y[train]),{0,1})
                self.assertEqual(set(y[val]),{0,1})
            seen.extend(test)
        self.assertEqual(sorted(seen),list(range(len(y))))

    def test_weights_balance_class_and_each_specimen(self):
        groups=np.array(['H1']*2+['H2']*4+['D1']*8+['D2']*3+['D3']*5)
        y=np.array([0]*6+[1]*16)
        w=sample_weights(y,groups)
        self.assertAlmostEqual(w[y==0].sum(),w[y==1].sum())
        self.assertAlmostEqual(w[groups=='H1'].sum(),w[groups=='H2'].sum())
        self.assertAlmostEqual(w[groups=='D1'].sum(),w[groups=='D2'].sum())
        self.assertAlmostEqual(w.mean(),1)

    def test_training_cap_never_uses_external_indices(self):
        g=np.repeat(['A','B','C'],20);c=np.tile(np.repeat(['x','y'],10),3)
        pool=np.arange(40)
        selected=sample_training(pool,g,c,3)
        self.assertEqual(len(selected),12)
        self.assertTrue(set(selected)<=set(pool))
        self.assertNotIn('C',g[selected])
        np.testing.assert_array_equal(selected,sample_training(pool,g,c,3))

    def test_int32_wrap_signed_shift_and_argmax(self):
        q=np.array([[127],[-128],[0]])
        weights=[[[127],[-128]]];biases=[[2147483647,-2147483648]]
        result=fixed_logits(q,weights,biases,4)
        expected=[]
        for row in q:
            values=[]
            for w,b in zip(weights[0],biases[0]):
                total=int(row[0])*w[0]+b
                total=((total+2**31)%(2**32))-2**31
                values.append(max(-128,min(127,total>>4)))
            expected.append(values)
        np.testing.assert_array_equal(result,expected)
        np.testing.assert_array_equal(fixed_logits([[0]],[[[0],[0]]],[[0,0]],0).argmax(axis=1),[0])

    def test_normalized_training_exports_equivalent_raw_input_network(self):
        rng=np.random.default_rng(12)
        x=rng.normal(size=(80,24));y=np.repeat([0,1],40)
        x[:,0]+=y*3
        groups=np.repeat([f'G{i}' for i in range(8)],10)
        conditions=np.repeat('condition',80)
        model,source,q,fit_ids,center,scale,info=fit_candidate(CANDIDATES[0],np.arange(80),x,y,groups,conditions)
        np.testing.assert_allclose(model.predict_proba(q/20),source.predict_proba(q),atol=1e-12)
        self.assertEqual(center.shape,(8,))
        self.assertEqual(info['training_windows'],80)

    def test_metrics_do_not_confuse_accuracy_with_balanced_accuracy(self):
        result=scores(np.array([0,0,1,1,1,1]),np.ones(6,dtype=int))
        self.assertAlmostEqual(result['accuracy'],2/3)
        self.assertEqual(result['balanced_accuracy'],.5)
        self.assertEqual(result['false_alarm_rate'],1)
        self.assertEqual(result['damaged_recall'],1)
        self.assertEqual(result['healthy_specificity'],0)

if __name__=='__main__':unittest.main()
