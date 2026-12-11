from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('change-record', {'change': 'event1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'append-change', {'change': None, 'report': 'report9', 'revision': 1, 'action': 'upsert'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'change-record', {'change': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'append-change', {'change': 'event1', 'report': 'report9', 'revision': 1, 'action': 'upsert'}, role='operator', code='constraint')

    def test_report_change_log(self):
        response = self.call('report-change-log', {'report': 'report9'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_change_pages(self):
        response = self.call('change-pages', {'since': 0}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_action_counts(self):
        response = self.call('action-counts', {}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_removed_index_events(self):
        response = self.call('removed-index-events', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_changes_by_centre(self):
        response = self.call('changes-by-centre', {'centre': 'hall-west'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_changes_at_revision(self):
        response = self.call('changes-at-revision', {'revision': 1}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_spurious_remove(self):
        self.rejected(409, 'append-change', {'change': 'bad', 'report': 'report9', 'revision': 1, 'action': 'remove'}, role='operator', code='stale_event')
