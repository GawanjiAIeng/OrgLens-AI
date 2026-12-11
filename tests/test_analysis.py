import unittest
from pathlib import Path
from core.analyzer import analyze,extract_duties,score
from core.readers import read_document
ROOT=Path(__file__).resolve().parents[1]

class AnalyzerTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.old=(ROOT/'samples/BEFORE_restructure.txt').read_text()
  cls.new=(ROOT/'samples/AFTER_restructure.txt').read_text()
 def test_extract(self):
  d=extract_duties('old',self.old)
  self.assertEqual(len(d),9)
  self.assertEqual(d[0].line_start,6)
 def test_exact_similarity(self):self.assertGreater(score('Manage cybersecurity controls','Manage cybersecurity controls'),.99)
 def test_related_similarity(self):self.assertGreater(score('Maintain backups and recovery procedures','Maintain data backups and recovery procedures'),.57)
 def test_dissimilarity(self):self.assertLess(score('Network outages','Employee engagement surveys'),.4)
 def test_duplicate(self):
  f=analyze('old',self.old,'new',self.new)['findings']
  self.assertTrue(any(x['type']=='duplicate' and len(x['after'])==2 for x in f))
 def test_transfer(self):self.assertTrue(any(x['type']=='transfer' for x in analyze('a',self.old,'b',self.new)['findings']))
 def test_missing(self):self.assertTrue(any(x['type']=='missing' for x in analyze('a',self.old,'b',self.new)['findings']))
 def test_new(self):self.assertTrue(any(x['type']=='new' for x in analyze('a',self.old,'b',self.new)['findings']))
 def test_all_findings_have_evidence(self):
  for f in analyze('a',self.old,'b',self.new)['findings']:
   self.assertTrue(f['before'] or f['after'])
   for ref in f['before']+f['after']:self.assertGreater(ref['line_start'],0)
 def test_txt(self):self.assertIn('Department:',read_document('hi.txt',b'Department: IT'))
 def test_bad_extension(self):
  with self.assertRaises(ValueError):read_document('foo.exe',b'abcd')
 def test_no_duties(self):
  with self.assertRaises(ValueError):analyze('a','HELLO','b','WORLD')

if __name__=='__main__':unittest.main()
