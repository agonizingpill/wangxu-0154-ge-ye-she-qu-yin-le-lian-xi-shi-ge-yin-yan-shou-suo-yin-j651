"""转场单：配对、最优性、冻结与重试。"""
from tests.base import ScenarioCase


def add_room(case, centre, name, reading, month=6, max_db=60):
    case.call('register-room', {'room': name, 'centre': centre, 'volume': 50, 'max_db': max_db, 'wall': 'panel'}, role='admin')
    case.call('record-report', {'report': name, 'room': name, 'reading': reading, 'inspector': 'Ayla', 'month': month, 'remarks': 'quiet'}, role='operator')


class TransferTests(ScenarioCase):
    def open(self, number, **fields):
        body = {'transfer_order': number, 'month': 6, 'east_centre': 'hall-east', 'west_centre': 'hall-west'}
        body.update(fields)
        return self.call('open-transfer', body, role='operator')

    def test_only_open_rooms_with_a_live_month_report_are_counted(self):
        for index, reading in enumerate((40, 44, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index in range(6):
            add_room(self, 'hall-east', f'gone{index}', 44)
            self.call('withdraw-report', {'report': f'gone{index}', 'revision': 1}, role='admin')
        self.call('suspend-room', {'room': 'e0', 'revision': 1}, role='admin')
        add_room(self, 'hall-east', 'e0b', 40)
        for index, reading in enumerate((44, 48, 52)):
            add_room(self, 'hall-west', f'w{index}', reading)

        response = self.open('count-only-live')
        self.assertEqual(response['east_available'], 3)
        self.assertEqual(response['west_available'], 3)
        self.assertEqual(response['pair_count'], 3)
        self.assertEqual(self.call('passing-readings', {'centre': 'hall-east'}, role='viewer')['count'], 3)

    def test_readings_view_does_not_show_withdrawn_reports(self):
        add_room(self, 'hall-east', 'live', 44)
        add_room(self, 'hall-east', 'gone', 44)
        self.call('withdraw-report', {'report': 'gone', 'revision': 1}, role='admin')
        records = self.call('passing-readings', {'centre': 'hall-east'}, role='viewer')['records']
        self.assertEqual([row['report'] for row in records], ['live'])

    def test_trial_and_optimal_pairing(self):
        for index, reading in enumerate((40, 44, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index, reading in enumerate((44, 48, 52)):
            add_room(self, 'hall-west', f'w{index}', reading)

        response = self.open('trial')
        self.assertEqual(response['pair_count'], 3)
        self.assertEqual(response['retunes'], 1)
        self.assertEqual(response['largest_difference'], 12)
        self.assertTrue(all(pair['difference'] <= response['largest_difference'] for pair in response['pairs']))
        self.assertEqual(len({pair['east_room'] for pair in response['pairs']}), 3)
        self.assertEqual(len({pair['west_room'] for pair in response['pairs']}), 3)

    def test_same_stop_count_prefers_closer_largest_pair(self):
        # Either matching retunes both pairs, but pairing 40-44 and 48-52 keeps
        # the largest gap at 4 dB instead of 12 dB.
        for index, reading in enumerate((40, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index, reading in enumerate((44, 52)):
            add_room(self, 'hall-west', f'w{index}', reading)
        response = self.open('close-first')
        self.assertEqual(response['retunes'], 2)
        self.assertEqual(response['largest_difference'], 4)
        gaps = sorted(pair['difference'] for pair in response['pairs'])
        self.assertEqual(gaps, [4, 4])

    def test_more_pairs_wins_before_retunes(self):
        # Pairing both rooms costs one retune; stopping one room earlier would
        # cost no retune but lose a pair, so both rooms are paired.
        add_room(self, 'hall-east', 'e0', 40)
        add_room(self, 'hall-east', 'e1', 60)
        add_room(self, 'hall-west', 'w0', 40)
        add_room(self, 'hall-west', 'w1', 44)
        response = self.open('pairs-first')
        self.assertEqual(response['pair_count'], 2)
        self.assertEqual(response['retunes'], 1)

    def test_unmatched_rooms_are_listed(self):
        for index, reading in enumerate((40, 44, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index, reading in enumerate((44, 48)):
            add_room(self, 'hall-west', f'w{index}', reading)
        response = self.open('short-west')
        self.assertEqual(response['pair_count'], 2)
        self.assertEqual(len(response['unmatched']), 1)
        self.assertEqual(response['unmatched'][0]['side'], 'east')

    def test_retry_returns_the_signed_pairs(self):
        for index, reading in enumerate((40, 44, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index, reading in enumerate((44, 48, 52)):
            add_room(self, 'hall-west', f'w{index}', reading)
        first = self.open('retry')
        self.call('withdraw-report', {'report': 'e1', 'revision': 1}, role='admin')
        again = self.call('open-transfer', {'transfer_order': 'retry'}, role='operator')
        self.assertEqual(again['pairs'], first['pairs'])
        self.assertEqual(again['east_available'], first['east_available'])
        self.assertEqual(again['largest_difference'], first['largest_difference'])

    def test_withdrawal_only_changes_the_next_order(self):
        for index, reading in enumerate((40, 44, 48)):
            add_room(self, 'hall-east', f'e{index}', reading)
        for index, reading in enumerate((44, 48, 52)):
            add_room(self, 'hall-west', f'w{index}', reading)
        self.open('before')
        self.call('withdraw-report', {'report': 'e0', 'revision': 1}, role='admin')
        after = self.open('after')
        self.assertEqual(after['east_available'], 2)
        self.assertEqual(after['pair_count'], 2)
        self.assertEqual(self.call('transfer-record', {'transfer_order': 'before'}, role='viewer')['east_available'], 3)

    def test_record_rejects_unknown_order(self):
        self.rejected(404, 'transfer-record', {'transfer_order': 'missing'}, role='viewer', code='missing_record')

    def test_rejects_invalid_input_and_role(self):
        self.rejected(400, 'open-transfer', {'month': 6}, role='operator', code='invalid_input')
        self.rejected(400, 'open-transfer', {'transfer_order': 'x', 'month': 13}, role='operator', code='invalid_input')
        self.rejected(403, 'open-transfer', {'transfer_order': 'x', 'month': 6}, role='viewer', code='forbidden')

    def test_same_hall_is_rejected(self):
        self.rejected(400, 'open-transfer', {'transfer_order': 'x', 'month': 6, 'east_centre': 'hall-east', 'west_centre': 'hall-east'}, role='operator', code='invalid_input')


class TransferThroughputTests(ScenarioCase):
    def test_sixty_orders_meet_the_response_budget(self):
        """96 rooms per hall in three equal reading tiers, 60 distinct orders."""
        from statistics import median
        from time import perf_counter

        tiers = {'hall-east': (40, 44, 48), 'hall-west': (44, 48, 52)}
        for centre, readings in tiers.items():
            for index in range(96):
                room = f'{centre[5]}-{index:03d}'
                add_room(self, centre, room, readings[index % 3])

        measured = []
        for index in range(60):
            started = perf_counter()
            response = self.call('open-transfer', {
                'transfer_order': f'sixty-{index}', 'month': 6,
                'east_centre': 'hall-east', 'west_centre': 'hall-west',
            }, role='operator')
            measured.append((perf_counter() - started) * 1000)
            self.assertEqual(response['east_available'], 96)
            self.assertEqual(response['west_available'], 96)
            self.assertEqual(response['pair_count'], 96)
            self.assertEqual(response['unmatched'], [])

        measured.sort()
        self.assertLessEqual(measured[int(len(measured) * 0.95) - 1], 15.0, f'p95 {measured[-3]:.2f} ms, median {median(measured):.2f} ms')
