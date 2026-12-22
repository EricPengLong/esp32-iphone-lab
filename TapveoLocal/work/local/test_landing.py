import unittest
from unittest.mock import patch
import jump

a=[129,627,391,475,868]
b=[145,616,368,489,745]
class Landing(unittest.TestCase):
    def run_case(self,frames):
        with patch.object(jump,'pair',side_effect=frames),patch.object(jump.time,'sleep'):
            return jump.landing(None,a,1012)
    def test_delayed(self):
        self.assertEqual(self.run_case([(a,1012),RuntimeError('画面不稳定'),(b,1014)]),(b,1014))
    def test_correction(self):
        self.assertEqual(self.run_case([(b,996)]*3),(b,996))
    def test_unchanged(self):
        with self.assertRaises(RuntimeError):self.run_case([(a,1012)]*6)
    def test_reset(self):
        with self.assertRaises(RuntimeError):self.run_case([(b,1)]*6)
    def test_link_error(self):
        with self.assertRaisesRegex(RuntimeError,'disconnected'):self.run_case([RuntimeError('disconnected')])
if __name__=='__main__':unittest.main()
