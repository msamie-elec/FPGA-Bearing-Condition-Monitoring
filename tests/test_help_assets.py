import unittest
from pathlib import Path
from PIL import Image
from bearing.help_view import PAGES,IP_URL,DATA_URL,ASSET

class HelpAssetTests(unittest.TestCase):
 def test_ip_repository_and_guide_coverage(self):
  self.assertEqual(IP_URL,'https://github.com/msamie-elec/FPGA-Configurable-Neural-Accelerator')
  self.assertIn('bearing-datacenter',DATA_URL)
  self.assertTrue({'System overview','Bearing & sensors','Signal processing','AI & training','FPGA architecture','Verification','Operation'}.issubset(PAGES))
 def test_every_figure_is_hires_with_svg(self):
  seen=set()
  for _,(_,figs) in PAGES.items():
   for stem in figs:
    seen.add(stem)
    png=ASSET/(stem+'.png');svg=ASSET/(stem+'.svg')
    self.assertTrue(png.is_file(),png)
    self.assertTrue(svg.is_file(),svg)
    with Image.open(png) as im:self.assertGreaterEqual(im.width,2000)
  self.assertEqual(len(seen),12)
  self.assertEqual(sum(len(f) for _,f in PAGES.values()),len(seen))
