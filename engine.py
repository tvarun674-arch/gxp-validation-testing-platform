def traceability(requirements, results):
    return {r: ("missing" if not results.get(r) else "passed" if all(x is True for x in results[r]) else "failed") for r in requirements}

import unittest
class EngineTests(unittest.TestCase):
    def test_traceability(self):
        self.assertEqual(traceability(["A","B","C"],{"A":[True],"B":[False]}),{"A":"passed","B":"failed","C":"missing"})
if __name__ == "__main__":
    unittest.main()
