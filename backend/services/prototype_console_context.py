"""Read-only capability discovery for the isolated fictional native console.

Grants are queried afresh; these hints never replace endpoint authorization.
No worker, admission, authority provider or persistent record is created here.
"""
from schemas.faculty_preference import FacultyPreferenceUpdate
from services.prototype_workload import PolicyError, require

VERSION = 'fictional-native-console-v1'


def context(adapter, principal):
    inputs, cycle = adapter.cycle.inputs, adapter.cycle

    def allowed(service, action, code=None):
        try:
            if service is inputs.workload:
                service.authorize(principal, action)
            else:
                service.authorize(principal, action, code)
            return True
        except PolicyError as exc:
            if exc.status == 403:
                return False
            raise

    capabilities = {
        'minimum_read': allowed(inputs.workload, 'read'),
        'minimum_configure': allowed(inputs.workload, 'configure'),
        **{action: allowed(inputs, action) for action in ['weights.read', 'weights.approve', 'prepare']},
        **{action: allowed(cycle, action) for action in ['run.create', 'run.read', 'run.segment',
            'run.stop', 'run.recover', 'review.decide', 'schedule.read', 'schedule.export']},
    }
    own = []
    for code in sorted(inputs.faculty):
        if allowed(inputs, 'preferences.read', code) and allowed(inputs, 'preferences.write', code):
            current = inputs.preference(principal, code)
            baseline = inputs._default_preference(code)
            priority = (baseline or inputs.priorities.get(code, {})).get('faculty_priority', 1)
            template = dict(current['preference']['body'] or FacultyPreferenceUpdate(faculty_priority=priority).model_dump())
            template.pop('faculty_code', None)  # Response identity is not an editable preference field.
            own.append(dict(faculty_code=code, current=current, template=template,
                timetable=allowed(cycle, 'faculty.timetable', code),
                eligible_subjects=sorted(inputs.faculty[code]['eligible_subjects'])))
    require(any(capabilities.values()) or own, 'CONSOLE_SCOPED_AUTHORITY_REQUIRED', 403)
    execution = dict(available=False, mode=adapter.transport.kind, reason=None)
    try:
        adapter.transport.validate()  # Read-only gate; no dispatch or new grant.
        execution['available'] = True
    except PolicyError as exc:
        execution['reason'] = exc.code
    return dict(contract=VERSION, scope=inputs.workload.scope.model_dump(), capabilities=capabilities,
        own_preferences=own, execution=execution, segment_seconds=60, run_lifetime_seconds=600,
        production_admission='BLOCKED', institutional_promotion=False,
        continuous_optimization='DISABLED', active_institutional_restore=False, seven_day='NO_GO')
