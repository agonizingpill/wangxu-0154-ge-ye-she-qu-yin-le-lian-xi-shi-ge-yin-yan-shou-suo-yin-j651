"""业务命令和角色边界。"""
from domain import room, report, change, generation, route, transfer

OPERATIONS = {
    'register-room': (room.register_room, ('admin',)),
    'room-record': (room.room_record, ('viewer', 'operator', 'admin')),
    'centre-inventory': (room.centre_inventory, ('viewer', 'operator', 'admin')),
    'studio-sizes': (room.studio_sizes, ('viewer', 'operator', 'admin')),
    'quiet-rooms': (room.quiet_rooms, ('viewer', 'operator', 'admin')),
    'panel-groups': (room.panel_groups, ('viewer', 'operator', 'admin')),
    'suspended-rooms': (room.suspended_rooms, ('operator', 'admin')),
    'open-volume': (room.open_volume, ('operator', 'admin')),
    'suspend-room': (room.suspend_room, ('admin',)),
    'record-report': (report.record_report, ('operator', 'admin')),
    'report-record': (report.report_record, ('viewer', 'operator', 'admin')),
    'room-reports': (report.room_reports, ('viewer', 'operator', 'admin')),
    'examiner-reports': (report.examiner_reports, ('operator', 'admin')),
    'monthly-proofs': (report.monthly_proofs, ('viewer', 'operator', 'admin')),
    'passing-readings': (report.passing_readings, ('viewer', 'operator', 'admin')),
    'closed-certificates': (report.closed_certificates, ('operator', 'admin')),
    'weak-soundroom': (report.weak_soundroom, ('operator', 'admin')),
    'withdraw-report': (report.withdraw_report, ('admin',)),
    'append-change': (change.append_change, ('operator', 'admin')),
    'change-record': (change.change_record, ('viewer', 'operator', 'admin')),
    'report-change-log': (change.report_change_log, ('viewer', 'operator', 'admin')),
    'change-pages': (change.change_pages, ('viewer', 'operator', 'admin')),
    'action-counts': (change.action_counts, ('viewer', 'operator', 'admin')),
    'removed-index-events': (change.removed_index_events, ('operator', 'admin')),
    'changes-by-centre': (change.changes_by_centre, ('operator', 'admin')),
    'changes-at-revision': (change.changes_at_revision, ('viewer', 'operator', 'admin')),
    'index-backlog': (change.index_backlog, ('viewer', 'operator', 'admin')),
    'build-generation': (generation.build_generation, ('admin',)),
    'generation-record': (generation.generation_record, ('viewer', 'operator', 'admin')),
    'generation-history': (generation.generation_history, ('viewer', 'operator', 'admin')),
    'posting-terms': (generation.posting_terms, ('viewer', 'operator', 'admin')),
    'report-posting-list': (generation.report_posting_list, ('viewer', 'operator', 'admin')),
    'candidate-coverage': (generation.candidate_coverage, ('viewer', 'operator', 'admin')),
    'obsolete-generations': (generation.obsolete_generations, ('operator', 'admin')),
    'branch-extensions': (generation.branch_extensions, ('operator', 'admin')),
    'retire-generation': (generation.retire_generation, ('admin',)),
    'stale-posting-review': (generation.stale_posting_review, ('operator', 'admin')),
    'open-route': (route.open_route, ('admin',)),
    'route-record': (route.route_record, ('viewer', 'operator', 'admin')),
    'gray-sets': (route.gray_sets, ('viewer', 'operator', 'admin')),
    'rollout-levels': (route.rollout_levels, ('viewer', 'operator', 'admin')),
    'full-gray': (route.full_gray, ('viewer', 'operator', 'admin')),
    'production-index': (route.production_index, ('operator', 'admin')),
    'generation-bindings': (route.generation_bindings, ('operator', 'admin')),
    'shift-traffic': (route.shift_traffic, ('admin',)),
    'search-reports': (route.search_reports, ('viewer', 'operator', 'admin')),
    'open-transfer': (transfer.open_transfer, ('operator', 'admin')),
    'transfer-record': (transfer.transfer_record, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def worker_once(conn):
    generation.reconcile(conn)
