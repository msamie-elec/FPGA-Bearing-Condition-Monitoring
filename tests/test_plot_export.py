import tempfile,zipfile,csv,io,json,unittest
from pathlib import Path
from bearing.plot_export import export_plots
class PlotExportTests(unittest.TestCase):
 def test_host_data_and_actual_scores_are_distinct(self):
  class Fake:
   time=[0.0,.001];vibration=[2.0,3.0];current=[4.,5.];frequency_hz=[0.,100.];vibration_amplitude=[0.,1.];current_amplitude=[0.,2.]
  with tempfile.TemporaryDirectory() as tmp:
   p=export_plots(Path(tmp)/'plots.zip',Fake(),[[1.2,3.4]],[dict(reference=[0,10],fpga=[0,10],cycles=68,match=True,elapsed=.3)],['vibration_rms','current_rms'])
   with zipfile.ZipFile(p) as z:
    self.assertEqual(set(z.namelist()),{'host_signal_samples.csv','host_fft.csv','host_feature_history.csv','sim_imp_score_history.csv','README.json'})
    scores=list(csv.DictReader(io.StringIO(z.read('sim_imp_score_history.csv').decode())))
    self.assertEqual(scores[0]['fpga_cycles'],'68')
    self.assertNotIn('fpga_vibration',z.read('host_signal_samples.csv').decode())
    meta=json.loads(z.read('README.json'))
    self.assertIn('Host',meta['signal_sources'])
