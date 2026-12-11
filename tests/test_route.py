from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('route-record', {'route': 'route-base'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'open-route', {'route': None, 'live_generation': 'base', 'gray_generation': 'base', 'percent': 0, 'salt': 'winter'}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'open-route', {'route': 'route-base', 'live_generation': 'base', 'gray_generation': 'base', 'percent': 0, 'salt': 'winter'}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'route-record', {'route': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'open-route', {'route': 'route-base', 'live_generation': 'base', 'gray_generation': 'base', 'percent': 0, 'salt': 'winter'}, role='admin', code='constraint')

    def test_gray_sets(self):
        response = self.call('gray-sets', {'live_generation': 'base'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_rollout_levels(self):
        response = self.call('rollout-levels', {}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_full_gray(self):
        response = self.call('full-gray', {}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_production_index(self):
        response = self.call('production-index', {}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_generation_bindings(self):
        response = self.call('generation-bindings', {'route': 'route-base'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_stale_switch(self):
        self.rejected(409, 'shift-traffic', {'route': 'route-base', 'revision': 2, 'live_generation': 'base', 'gray_generation': 'base', 'percent': 0}, role='admin', code='route_revision')
