import unittest
from pipeline import generate, run, validate, SLA_DAYS


class PipelineTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(run(), run())

    def test_reconciliation(self):
        r = run(); self.assertEqual(r['quality'], {'raw':365,'accepted':360,'rejected':5,'reconciliation':True})
        self.assertEqual(sum(g['total'] for g in r['groups']), 360)

    def test_reject_reasons(self):
        _, rejects = validate(generate())
        self.assertEqual(len({r['reason'] for r in rejects}), 5)

    def test_rollup_conservation(self):
        r = run()
        for g in r['groups']:
            self.assertEqual(g['total'], g['resolved'] + g['open'])
            self.assertLessEqual(g['breached'], g['resolved'])
            self.assertGreaterEqual(g['cost_units'], 0)
        accepted, _ = validate(generate())
        self.assertEqual(sum(g['cost_units'] for g in r['groups']),sum(row[-1] for row in accepted))

    def test_boundary_and_empty(self):
        rows = generate()[:1]
        rows[0].update(status='Resolved', opened='2026-01-01', closed='2026-01-04')
        self.assertEqual(len(validate(rows)[0]), 1)
        self.assertEqual(validate([]), ([], []))
        self.assertEqual(SLA_DAYS, 3)
