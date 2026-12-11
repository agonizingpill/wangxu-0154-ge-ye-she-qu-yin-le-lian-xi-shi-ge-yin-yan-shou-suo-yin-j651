from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('room-record', {'room': 'reed'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'register-room', {'room': None, 'centre': 'hall-west', 'volume': 43, 'max_db': 52, 'wall': 'double panel'}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'register-room', {'room': 'reed', 'centre': 'hall-west', 'volume': 43, 'max_db': 52, 'wall': 'double panel'}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'room-record', {'room': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'register-room', {'room': 'reed', 'centre': 'hall-west', 'volume': 43, 'max_db': 52, 'wall': 'double panel'}, role='admin', code='constraint')

    def test_centre_inventory(self):
        response = self.call('centre-inventory', {'centre': 'hall-west'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_studio_sizes(self):
        response = self.call('studio-sizes', {'low': 40, 'high': 60}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_quiet_rooms(self):
        response = self.call('quiet-rooms', {'maximum': 52}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_panel_groups(self):
        response = self.call('panel-groups', {'centre': 'hall-west'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_suspended_rooms(self):
        response = self.call('suspended-rooms', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_open_volume(self):
        response = self.call('open-volume', {}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_bad_volume(self):
        self.rejected(400, 'register-room', {'room': 'wrong', 'centre': 'hall-west', 'volume': 0, 'max_db': 52, 'wall': 'double panel'}, role='admin', code='invalid_input')
