"""Scoped read-only discovery. No browser, process worker or institutional data."""
import copy
from contextlib import closing
import hashlib
from pathlib import Path
import pytest
from services.ga_worker_contract import fictional_source
try:
    fictional_source()
except ValueError:
    pytest.skip('Owned empty-import snapshot required', allow_module_level=True)

from services.prototype_console_context import context
from services.prototype_native_adapter import NativeAdapter
from services.prototype_workload import PolicyError
from schemas.faculty_preference import FacultyPreferenceUpdate
from tests.test_prototype_cycle import create
from tests.test_prototype_native_adapter import adapter_for
from tests.test_prototype_workload import PRINCIPAL
from tests.test_prototype_inputs import CHAIR, FACULTY, UNSCOPED, Preference


def test_context_is_readonly_and_default_windows_gate_remains_blocked():
    cycle = create(); adapter = NativeAdapter(cycle)
    roots = [cycle.storage.root, cycle.inputs.storage.root, cycle.inputs.workload.store.root, adapter.journal.storage.root]
    def hashes():
        return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for root in roots
                for p in Path(root).rglob('*') if p.is_file()}
    before = hashes(); value = context(adapter, PRINCIPAL)
    assert value['execution']['available'] is False
    assert value['execution']['reason'] == 'NATIVE_PRESERVATION_PROVIDER_UNCONFIGURED'
    assert value['capabilities']['run.segment'] and not value['capabilities']['review.decide']
    assert value['own_preferences'] == [] and value['seven_day'] == 'NO_GO'
    assert hashes() == before


@pytest.mark.parametrize('principal,chair,own', [(PRINCIPAL, False, 0), (CHAIR, True, 0), (FACULTY, False, 1)])
def test_context_uses_explicit_grants_not_account_role(principal, chair, own):
    cycle = create(); value = context(adapter_for(cycle), principal)
    assert value['capabilities']['review.decide'] is chair
    assert value['capabilities']['weights.approve'] is chair
    assert len(value['own_preferences']) == own
    assert value['execution']['mode'] == 'OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE'
    assert value['production_admission'] == 'BLOCKED'
    if own:
        row = value['own_preferences'][0]
        assert row['faculty_code'] == 2 and row['timetable']
        assert row['eligible_subjects'] == ['SYN-WB']
        parsed = FacultyPreferenceUpdate.model_validate(row['template'])
        assert parsed.faculty_priority >= 1 and 'faculty_code' not in row['template']


def test_no_scoped_grant_and_revocation_are_not_cached():
    cycle = create(); adapter = adapter_for(cycle)
    with pytest.raises(PolicyError, match='CONSOLE_SCOPED_AUTHORITY_REQUIRED'):
        context(adapter, UNSCOPED)
    assert context(adapter, CHAIR)['capabilities']['review.decide']
    cycle.directory.revoked = True
    assert not context(adapter, CHAIR)['capabilities']['review.decide']


def test_server_priority_template_and_saved_preference_round_trip():
    cycle = create(); adapter = adapter_for(cycle)
    # Hypothetical server input, never a changed source dataset.
    cycle.inputs.priorities[2] = {'faculty_priority': 7}
    row = context(adapter, FACULTY)['own_preferences'][0]
    assert row['template']['faculty_priority'] == 7
    from uuid import uuid4
    command = Preference(request_id=str(uuid4()), expected_revision=0,
        preference=FacultyPreferenceUpdate.model_validate(row['template']))
    cycle.inputs.save_preference(FACULTY, 2, command)
    reloaded = context(adapter, FACULTY)['own_preferences'][0]
    assert reloaded['current']['preference']['revision'] == 1
    assert FacultyPreferenceUpdate.model_validate(reloaded['template']).faculty_priority == 7


def test_context_never_dispatches_or_admits(monkeypatch):
    cycle = create(); adapter = adapter_for(cycle)
    def denied(*_args, **_kwargs):
        pytest.fail('Capability discovery must not dispatch or admit')
    monkeypatch.setattr(adapter.transport, 'execute', denied)
    monkeypatch.setattr(cycle, 'admit', denied)
    context(adapter, PRINCIPAL)
    with closing(cycle.db()) as db:
        assert db.execute('SELECT COUNT(*) FROM runs').fetchone()[0] == 0
