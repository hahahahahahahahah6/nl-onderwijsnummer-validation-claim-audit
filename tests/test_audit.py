import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nl_onderwijsnummer_validation_claim_audit.audit import NEGATIVE_ID, POSITIVE_ID, audit_path, main

ROOT = Path(__file__).resolve().parents[1]

def write(root, name, text):
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

class AuditTests(unittest.TestCase):
    def test_self_audit(self):
        self.assertEqual(audit_path(ROOT)[0], [])

    def test_subjects_and_fences(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Validates student number.\nValidates Dutch student number number.\nValidates Netherlands student number.\nValidates onderwijsnummer.\nValidates onderwijsnummers.\nValidates Dutch education number.\nValidates nl.onderwijsnummer.\nValidates stdnum.nl.onderwijsnummer.\n```\nValidates Dutch education number\n```\n')
            findings, _ = audit_path(tmp)
            self.assertEqual([f['line'] for f in findings], [2, 3, 4, 5, 6, 7, 8])
            self.assertTrue(all(f['id'] == POSITIVE_ID for f in findings))

    def test_evidence_calls_and_severity(self):
        examples = ['from stdnum.nl import onderwijsnummer\nonderwijsnummer.validate("x")', 'import stdnum.nl.onderwijsnummer as v\nv.is_valid("x")', 'from stdnum.nl.onderwijsnummer import validate as check\ncheck("x")', 'from stdnum import nl as m\nm.onderwijsnummer.validate("x")', 'import stdnum.nl.onderwijsnummer\nstdnum.nl.onderwijsnummer.is_valid("x")']
        for source in examples:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'No Dutch student number validation is provided.\n')
                write(tmp, 'tests/test_x.py', source)
                findings, _ = audit_path(tmp)
                self.assertEqual([(f['id'], f['severity']) for f in findings], [(NEGATIVE_ID, 'medium')])
                write(tmp, 'app.py', source)
                self.assertEqual(audit_path(tmp)[0][0]['severity'], 'high')

    def test_non_evidence(self):
        sources = ['from stdnum.nl.onderwijsnummer import validate', 'from stdnum.nl import onderwijsnummer\nonderwijsnummer.compact("x")', 'from stdnum.nl import onderwijsnummer\nonderwijsnummer.checksum("x")', 'def validate_nl_onderwijsnummer(x): return True']
        sources += [f'from stdnum.{module} import validate\nvalidate("x")' for module in ('nl.btw', 'nl.identiteitskaartnummer', 'nl.bsn', 'luhn')]
        for source in sources:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                write(tmp, 'README.md', 'Validates Dutch student number numbers.\n')
                write(tmp, 'app.py', source)
                self.assertEqual([f['id'] for f in audit_path(tmp)[0]], [POSITIVE_ID])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, 'README.md', 'Dutch student number validation is supported.\n')
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(['audit', tmp, '--json', '--verbose']), 1)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload['findings'][0]['id'], POSITIVE_ID)
            self.assertIn('scanned', payload)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(['audit', tmp, '--ignore', POSITIVE_ID]), 0)
                with self.assertRaises(SystemExit) as ctx:
                    main(['--version'])
                self.assertEqual(ctx.exception.code, 0)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(['audit', str(Path(tmp) / 'missing')]), 2)
                self.assertEqual(main([]), 2)

class StdnumFactsTests(unittest.TestCase):
    def test_live_facts(self):
        try:
            from stdnum.nl import onderwijsnummer as module, bsn
            from stdnum.exceptions import InvalidFormat, InvalidLength, InvalidChecksum
        except ImportError:
            self.skipTest('python-stdnum not installed')
        self.assertEqual(list(module.__all__), ['compact', 'validate', 'is_valid'])
        self.assertIs(module.compact, bsn.compact)
        self.assertIs(module.checksum, bsn.checksum)
        for name in ('format', 'calc_check_digit', 'calc_check_digits', 'info', 'split', 'mask', 'get_type', 'convert', 'to_bsn', 'clean'):
            self.assertFalse(hasattr(module, name), name)
        for value in ('101222331', '1012.22.331', '10 12 22 331', '10-12-22-331', '１０１２２２３３１'):
            self.assertEqual(module.validate(value), '101222331')
            self.assertTrue(module.is_valid(value))
        for value, expected in [('', '000000000'), ('10122233', '010122233'), (' 10-12.22 331 ', '101222331'), ('10_1222331', '10_1222331'), ('10\t1222331', '10\t1222331'), ('NL101222331', 'NL101222331')]:
            self.assertEqual(module.compact(value), expected)
        for error, values in [(InvalidFormat, ('', '000000000', 'abc', '10122233', '2112.22.337', '012345678', 'NL101222331', '10_1222331', '10\t1222331')), (InvalidLength, ('1012.22.3333', '1012223311')), (InvalidChecksum, ('100252333', '101222332', '100000000'))]:
            for value in values:
                with self.subTest(value=value), self.assertRaises(error):
                    module.validate(value)
                self.assertFalse(module.is_valid(value))

if __name__ == '__main__':
    unittest.main()
