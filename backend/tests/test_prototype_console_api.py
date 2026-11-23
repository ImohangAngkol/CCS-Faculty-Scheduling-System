"""Cookie/CSRF integration and a loopback HTTP check, never native/Edge acceptance."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import socket
import threading
import time
from uuid import UUID, uuid4
import pytest
from services.ga_worker_contract import fictional_source
try:
    fictional_source()
except ValueError:
    pytest.skip('Owned empty-import snapshot required', allow_module_level=True)


@pytest.fixture
def host(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from identity_models import Base, User, FacultyIdentityRecord
    from services import auth_service as auth
    from routers.prototype_native import create_app
    from tests.test_prototype_cycle import create
    from tests.test_prototype_native_adapter import adapter_for
    from tests.test_prototype_inputs import CHAIR_ID, FACULTY_ID, FACULTY
    from tests.test_prototype_workload import ACTOR, OTHER
    cycle = create(); cycle.offline_qualification = False; adapter = adapter_for(cycle)
    engine = create_engine('sqlite:///'+str(adapter.journal.storage.root/'console-identity.sqlite3'),
                           connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine); password = secrets.token_urlsafe(24)
    with Session(engine) as db, db.begin():
        db.add(FacultyIdentityRecord(id=UUID(FACULTY.faculty_id), display_code='SYN-F2', name='Fictional Faculty 2'))
        for actor, label, role, faculty in [(ACTOR, 'scheduler', 'admin', None), (CHAIR_ID, 'chair', 'admin', None),
            (FACULTY_ID, 'faculty', 'faculty', UUID(FACULTY.faculty_id)), (OTHER, 'unscoped', 'admin', None)]:
            db.add(User(id=UUID(actor), username=label+'@fictional.invalid', role=role, faculty_id=faculty,
                        password_hash=auth.hash_password(password)))
    def identity_db():
        with Session(engine) as db:
            yield db
    monkeypatch.setenv('AUTH_ALLOWED_ORIGINS', 'http://localhost:5173')
    monkeypatch.setenv('AUTH_COOKIE_SECURE', 'false')
    yield create_app(adapter, identity_db), adapter, password
    engine.dispose()


def login(client, label, password):
    reply = client.post('/api/auth/login', json={'username': label+'@fictional.invalid', 'password': password},
                        headers={'Origin': 'http://localhost:5173'})
    assert reply.status_code == 200
    return {'Origin': 'http://localhost:5173', 'X-CSRF-Token': reply.json()['csrf_token']}


def test_assets_and_authentication_boundaries(host):
    from fastapi.testclient import TestClient
    app, _, password = host
    with TestClient(app) as client:
        page = client.get('/prototype/native')
        assert page.status_code == 200 and 'script-src' in page.headers['Content-Security-Policy']
        for asset in ['console.mjs', 'model.mjs', 'client.mjs', 'style.css']:
            assert client.get('/prototype/native/'+asset).status_code == 200
        assert client.get('/api/prototype/native-v1/context').status_code == 401
        login(client, 'unscoped', password)
        assert client.get('/api/prototype/native-v1/context').status_code == 403
        login(client, 'faculty', password)
        context = client.get('/api/prototype/native-v1/context').json()
        assert context['own_preferences'][0]['faculty_code'] == 2
        assert not context['capabilities']['run.create']
        assert client.get('/api/prototype/inputs/preferences/1').status_code == 403
        assert client.get('/api/auth/me').json()['csrf_token']


def test_complete_console_API_workflow_genuine_original_GA(host):
    from fastapi.testclient import TestClient
    app, adapter, password = host
    records = []
    with TestClient(app) as client:
        headers = login(client, 'faculty', password)
        row = client.get('/api/prototype/native-v1/context').json()['own_preferences'][0]
        body = row['template'] | {'preferred_subjects': ['SYN-WB'], 'preferred_days': ['S'],
            'use_day_preference': True, 'day_importance': 5}
        saved = client.put('/api/prototype/inputs/preferences/2', json=dict(request_id=str(uuid4()),
            expected_revision=0, preference=body), headers=headers)
        assert saved.status_code == 200
        headers = login(client, 'chair', password)
        weights = client.get('/api/prototype/inputs/weights').json()
        command = dict(request_id=str(uuid4()), expected_revision=weights['policy']['revision'], penalties={'day_penalty': 17})
        assert client.post('/api/prototype/inputs/weights/approve', json=command).status_code == 403
        assert client.post('/api/prototype/inputs/weights/approve', json=command, headers=headers).status_code == 200
        headers = login(client, 'scheduler', password)
        assert client.post('/api/prototype/inputs/weights/approve', json=command, headers=headers).status_code == 403
        policy = client.get('/api/prototype/workload').json()
        minimum = {'expected_revision': policy['policy']['revision'], 'minimums': [{'faculty_code': 2, 'minimum_teaching_units': 3}]}
        assert client.put('/api/prototype/workload', json=minimum, headers=headers).status_code == 200
        selection = client.get('/api/prototype/inputs/selection').json()
        freeze = {k: selection[k] for k in ['minimum_revision', 'minimum_digest', 'weights_revision', 'weights_digest', 'preferences_digest']}
        freeze['request_id'] = str(uuid4())
        prepared = client.post('/api/prototype/inputs/prepare', json=freeze, headers=headers).json()
        admitted = client.post('/api/prototype/cycle/admissions', json=dict(request_id=str(uuid4()),
            preparation_id=prepared['preparation_id']), headers=headers)
        assert admitted.status_code == 201
        run = admitted.json()['run_id']; url = '/api/prototype/native-v1/runs/'+run
        assert client.get(url).json()['run']['generated'] is False
        for _ in range(2):
            nonce = str(uuid4())
            reply = client.post(url+'/segment', json={'request_id': nonce}, headers=headers)
            assert reply.status_code == 200
            actual = reply.json(); records.append(actual)
            assert client.post(url+'/segment', json={'request_id': nonce}, headers=headers).json() == actual
        assert actual['run']['state'] == 'COMPLETED'
        result = actual['run']['result']
        assert result['original_result']['schedule'] and result['original_result']['best_fitness'] == 450
        assert result['qualification']['fully_feasible_under_captured_policy']
        assert result['provenance']['weights_policy']['body']['day_penalty'] == 17
        assert not actual['native_result_verified'] and not actual['physical_exit_verified']
        assert client.get(url).json() == actual
        assert client.get('/api/prototype/cycle/compare/'+run+'/'+run).json()['tie']
        for kind in ['json', 'csv', 'txt']:
            export = client.get(url+'/export/'+kind)
            assert export.status_code == 200 and export.headers['Cache-Control'] == 'no-store'
            assert adapter.transport.kind in export.text
        headers = login(client, 'chair', password)
        decision = dict(request_id=str(uuid4()), expected_review=0,
            candidate_fingerprint=actual['run']['latest_candidate_fingerprint'], decision='APPROVE', explanation='Fictional API review')
        assert client.post('/api/prototype/cycle/runs/'+run+'/decision', json=decision, headers=headers).status_code == 200
        assert client.get('/api/prototype/cycle/versions').json()[0]['version'] == 1
        headers = login(client, 'faculty', password)
        timetable = client.get('/api/prototype/cycle/timetable/2').json()
        assert timetable['version'] == 1 and timetable['workload']['assigned_units'] == 3
        assert client.get(url).status_code == 403
    evidence = os.environ.get('SCHEDULING_INCREMENT_EVIDENCE')
    if evidence:
        # Fictional verified server responses only; never cookies/passwords.
        target = Path(evidence)/'console-workflow.json'
        with target.open('x', encoding='utf-8') as stream:
            json.dump(dict(classification='ASGI_HTTP_REAL_GA_IN_PROCESS_NOT_NATIVE_NOT_BROWSER',
                           records=records, timetable=timetable), stream, indent=2)


def test_real_loopback_HTTP_readonly_context_and_assets(host):
    import httpx
    import uvicorn
    app, _, password = host
    sock = socket.socket(); sock.bind(('127.0.0.1', 0)); sock.listen(32)
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level='critical', access_log=False))
    thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
    thread.start()
    try:
        deadline = time.monotonic()+10
        while not server.started and thread.is_alive() and time.monotonic() < deadline:
            time.sleep(.02)
        assert server.started
        with httpx.Client(base_url=f'http://127.0.0.1:{port}', timeout=10) as client:
            assert client.get('/prototype/native').status_code == 200
            login(client, 'scheduler', password)
            value = client.get('/api/prototype/native-v1/context')
            assert value.status_code == 200 and value.headers['Cache-Control'] == 'no-store'
            assert value.json()['execution']['mode'] == 'OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE'
    finally:
        server.should_exit = True; thread.join(10); sock.close()
    assert not thread.is_alive()
