import unittest
from gto.qualification.residual_eval.witness_adapter import strict_witness
class Witness(unittest.TestCase):
    def test_existing_raise_on_failure_none_is_checked_not_skipped(self):
        calls=[]
        def check():calls.append(1)
        self.assertTrue(strict_witness(check)());self.assertEqual(calls,[1])
    def test_refusal_and_exception_are_not_swallowed(self):
        for x in (False,0,'PASS'):
            with self.assertRaises(ValueError):strict_witness(lambda:x)()
        def fail():raise RuntimeError('array mismatch')
        with self.assertRaisesRegex(RuntimeError,'array mismatch'):strict_witness(fail)()
if __name__=='__main__':unittest.main(verbosity=2)
