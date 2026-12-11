from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('report-record', {'report': 'report9'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'record-report', {'report': None, 'room': 'reed', 'reading': 47, 'inspector': 'Ayla', 'month': 2, 'remarks': 'quiet cello panel'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'report-record', {'report': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'record-report', {'report': 'report9', 'room': 'reed', 'reading': 47, 'inspector': 'Ayla', 'month': 2, 'remarks': 'quiet cello panel'}, role='operator', code='constraint')

    def test_room_reports(self):
        response = self.call('room-reports', {'room': 'reed'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_examiner_reports(self):
        response = self.call('examiner-reports', {'inspector': 'Ayla'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_monthly_proofs(self):
        response = self.call('monthly-proofs', {'room': 'reed'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_passing_readings(self):
        response = self.call('passing-readings', {'centre': 'hall-west'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_closed_certificates(self):
        response = self.call('closed-certificates', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_weak_soundroom(self):
        response = self.call('weak-soundroom', {'centre': 'hall-west'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_overlimit_sound_report(self):
        self.rejected(409, 'record-report', {'report': 'wrong', 'room': 'reed', 'reading': 70, 'inspector': 'Ayla', 'month': 2, 'remarks': 'quiet cello panel'}, role='operator', code='failed_acoustics')
