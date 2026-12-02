import unittest
from pathlib import Path
import tkinter as tk

class LiveLayoutTest(unittest.TestCase):
    def test_empty_and_paired_history(self):
        from bearing.monitor import Monitor
        try: m=Monitor()
        except tk.TclError: self.skipTest('Display unavailable')
        try:
            m.update(); m.load_model(Path('build/bearing/topology_search/bearing_model.json')); m.update()
            m.draw_network(); self.assertFalse(m.pairs)
            m._preview(); m.update(); self.assertEqual(len(m.pairs),1)
            # Mock a returned FPGA response; not physical hardware evidence.
            r=dict(m.pairs[-1]); r.update(fpga=list(r['reference']),match=True,cycles=50,reference_class=0,**{'class':0})
            m.show_result('Virtual',m.values(),r); m.update()
            for var in (m.sim_plot,m.imp_plot,m.weight_plot,m.activity_plot):
                var.set(not var.get()); m.draw_network()
            m.inspect(('edge',0,0,0)); m.inspect(('node',1,0)); m.update()
            m.reset(); m.update(); self.assertFalse(m.pairs)
        finally: m.close()
