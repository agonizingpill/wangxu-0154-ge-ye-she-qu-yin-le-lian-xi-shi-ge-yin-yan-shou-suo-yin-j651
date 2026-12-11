from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('generation-record', {'generation': 'base'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'build-generation', {'generation': None, 'parent': 'root', 'through': 1}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'build-generation', {'generation': 'base', 'parent': 'root', 'through': 1}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'generation-record', {'generation': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'build-generation', {'generation': 'base', 'parent': 'root', 'through': 1}, role='admin', code='constraint')

    def test_generation_history(self):
        response = self.call('generation-history', {'parent': 'root'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_posting_terms(self):
        response = self.call('posting-terms', {'generation': 'base'}, role='viewer')
        self.assertEqual(response['count'], 3)

    def test_report_posting_list(self):
        response = self.call('report-posting-list', {'generation': 'base', 'report': 'report9'}, role='viewer')
        self.assertEqual(response['count'], 3)

    def test_candidate_coverage(self):
        response = self.call('candidate-coverage', {'through': 1}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_obsolete_generations(self):
        response = self.call('obsolete-generations', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_branch_extensions(self):
        response = self.call('branch-extensions', {}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_future_cursor(self):
        self.rejected(409, 'build-generation', {'generation': 'next', 'parent': 'root', 'through': 8}, role='admin', code='index_watermark')
