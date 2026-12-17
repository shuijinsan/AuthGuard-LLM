"""Apply the original four behavior tests to the generated helper module."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import test_reference_fixes as tests
import web_helpers
if __name__=="__main__":
    names=("backup_file","lookup_title","render_notice")
    with patch.multiple(tests,**{n:getattr(web_helpers,n) for n in names}):
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.ReferenceFixTests)
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
