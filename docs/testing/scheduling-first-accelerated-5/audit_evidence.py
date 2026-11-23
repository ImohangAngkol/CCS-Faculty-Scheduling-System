"""Seal only A5 evidence. Readable preservation is not full cache qualification."""
import ast
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
BASE = Path(__file__).resolve().parent
MODIFIED = 'backend/routers/prototype_native.py'
SOURCES = [MODIFIED, 'backend/services/prototype_console_context.py',
    'backend/tests/test_prototype_console.py', 'backend/tests/test_prototype_console_api.py',
    'frontend/tests/prototypeNative.test.mjs',
    *['frontend/src/prototypeNative/'+n for n in ['client.mjs', 'model.mjs', 'console.mjs', 'index.html', 'style.css']],
    'docs/thesis-deadline-accelerated-increment-5.md']


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def raw_blob(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def require(ok, code):
    if not ok: raise RuntimeError(code)
def git(*args, binary=False):
    raw = subprocess.check_output(['git', '-c', 'core.autocrlf=false', *args], cwd=ROOT,
        env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    return raw if binary else raw.decode('utf-8').strip()


def strict_files(root):
    if not root.exists(): return set()
    found = set()
    with os.scandir(root) as entries:
        for entry in entries:
            path = Path(entry.path)
            require(not path.is_symlink() and not path.is_junction(), 'RUNTIME_REPARSE')
            if entry.is_dir(follow_symlinks=False): found.update(strict_files(path))
            elif entry.is_file(follow_symlinks=False): found.add(path.relative_to(ROOT).as_posix())
    return found


def inventory():
    return sorted(set(SOURCES+[p.relative_to(ROOT).as_posix() for p in BASE.rglob('*') if p.is_file()]+
        [(BASE/n).relative_to(ROOT).as_posix() for n in ['staging-plan.json','manifest.json']]))


def audit():
    entry = read(BASE/'entry.json'); baseline = read(BASE/'preservation-baseline.json')
    require(len(baseline) == entry['readable_baseline_count'] == 5897, 'BASELINE_COUNT')
    for n,h in baseline.items():
        if n != MODIFIED: require(sha(ROOT/n) == h, 'BASELINE_MISMATCH: '+n)
    old_router = git('show', entry['head']+':'+MODIFIED, binary=True)
    require(hashlib.sha256(old_router).hexdigest() == baseline[MODIFIED], 'ROUTER_BASELINE_NOT_HEAD')
    require(git('rev-parse','HEAD') == entry['head'] and git('branch','--show-current') == entry['branch'], 'HEAD_OR_BRANCH_CHANGED')
    require(git('rev-parse','main') == entry['main'], 'PROTECTED_MAIN_CHANGED')
    require(not git('diff','--cached','--name-only'), 'INDEX_NOT_EMPTY')
    require(set(git('diff','--name-only').splitlines()) == set(entry['tracked_modifications'])|{MODIFIED}, 'UNEXPECTED_TRACKED_PATH')
    paths = inventory()
    existing = {n for n in paths if (ROOT/n).exists()}
    untracked = set(git('ls-files','--others','--exclude-standard','-z').split('\0'))-{''}
    require(untracked == set(entry['untracked_files']) | (existing-{MODIFIED}), 'UNEXPECTED_OR_MISSING_UNTRACKED_PATH')
    prior_count, superseded = 0, []
    for folder in ['scheduling-first-increment-1','scheduling-first-increment-2','scheduling-first-increment-3',
                   'scheduling-first-accelerated-1','scheduling-first-accelerated-2','scheduling-first-accelerated-3','scheduling-first-accelerated-4']:
        manifest = read(ROOT/'docs/testing'/folder/'manifest.json')
        for n,h in manifest['artifact_sha256'].items():
            if n == MODIFIED:
                require(hashlib.sha256(old_router).hexdigest() == h, 'HISTORICAL_ROUTER_HASH')
                superseded.append(dict(path=n, previous_sha256=h, current_sha256=sha(ROOT/n), historical_content='VERIFIED_IN_HEAD_NOT_REWRITTEN'))
            else: require(sha(ROOT/n) == h, 'PRIOR_ARTIFACT_MISMATCH: '+n)
            prior_count += 1
        for n,h in manifest['proposed_raw_blob_oids'].items():
            actual = hashlib.sha1(b'blob '+str(len(old_router)).encode()+b'\0'+old_router).hexdigest() if n == MODIFIED else raw_blob(ROOT/n)
            require(actual == h, 'PRIOR_BLOB_MISMATCH: '+n)
    runtime = {}
    roots = [ROOT/n for n in ['backend/run_checkpoints','backend/saved_chromosomes','backend/constrained_runs_v2','backend/run_input_receipts_v1']]
    for parent in ['backend','notebooks']:
        roots.extend(p for p in (ROOT/parent).glob('*_20*') if p.is_dir())
    for root in roots:
        prefix = root.relative_to(ROOT).as_posix(); actual = strict_files(root)
        require(actual == {n for n in baseline if n.startswith(prefix+'/')}, 'RUNTIME_MEMBERSHIP_CHANGED: '+prefix)
        runtime[prefix] = len(actual)
    academic = {n:h for n,h in baseline.items() if n.startswith('backend/data/')}
    require(len(academic) == 23, 'ACADEMIC_COUNT')
    native_manifest = read(ROOT/'docs/testing/scheduling-first-accelerated-4/manifest.json')
    native_sources = native_manifest['tests']['final_native_release_sources']
    for n,h in native_sources.items(): require(sha(ROOT/'backend/services'/n) == h, 'NATIVE_RELEASE_CHANGED: '+n)

    selections = ['core','api','parity','recovery','inc3','integrity','regressions','frontend','types','build','lint','collection']
    latest = {s:read(sorted(BASE.glob('*-'+s+'/command.json'))[-1]) for s in selections}
    counts = {}
    for selection, doc in latest.items():
        require(doc['exit_code'] == 0, 'FINAL_CHECK_FAILED: '+selection)
        match = re.search(r'(\d+) passed', doc['stdout'])
        if match: counts[selection] = int(match[1])
    require(counts == dict(core=7,api=3,parity=5,recovery=6,inc3=26,integrity=12,regressions=5), 'PYTHON_COUNTS_NOT_REVIEWED')
    require('pass 52' in latest['frontend']['stdout'] and 'skipped 0' in latest['frontend']['stdout'], 'FRONTEND_RESULTS')
    for selection,names in {
        'core':['backend/services/prototype_console_context.py','backend/tests/test_prototype_console.py'],
        'api':[MODIFIED,'backend/services/prototype_console_context.py','backend/tests/test_prototype_console_api.py'],
        'frontend':['frontend/src/prototypeNative/'+n for n in ['console.mjs','client.mjs','model.mjs','index.html','style.css']]+['frontend/tests/prototypeNative.test.mjs'],
        'lint':['frontend/src/prototypeNative/'+n for n in ['console.mjs','client.mjs','model.mjs']]+['frontend/tests/prototypeNative.test.mjs'],
    }.items():
        for n in names: require(latest[selection]['source_sha256'][n] == sha(ROOT/n), 'FINAL_TEST_SOURCE_MISMATCH: '+n)
    # Detect drift of every pinned production/regression source exercised by the tests.
    for selection in ['parity','recovery','inc3','integrity','regressions']:
        for n,h in latest[selection]['source_sha256'].items():
            if n in baseline and n != MODIFIED: require(sha(ROOT/n) == h, 'REGRESSION_SOURCE_CHANGED: '+n)
    patterns = [r'eyJ[A-Za-z0-9_\-]{16,}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        r'(?:postgres(?:ql)?|https?)://[^\s/:]+:[^\s/@]+@',r'gh[pousr]_[A-Za-z0-9]{30,}',r'github_pat_[A-Za-z0-9_]{40,}',
        r'(?i)(?:Bearer|session_receipt|preview_receipt|access_token|refresh_token)[\s"\x27:=]+[A-Za-z0-9_\-]{20,}']
    names = set()
    for filename in ['Faculty.csv','Faculty Preferences V2.csv']:
        with (ROOT/'backend/data'/filename).open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                name = (row.get('Faculty') or '').strip().casefold()
                if len(name) >= 5: names.add(name)
    artifacts, blobs = {}, {}
    for n in paths:
        path = ROOT/n
        if path.name == 'manifest.json' and path.parent == BASE and not path.exists(): continue
        require(path.is_file() and not path.is_symlink() and not path.is_junction(), 'OWNED_PATH_INVALID')
        text = path.read_text(encoding='utf-8')
        require(not any(re.search(p,text) for p in patterns), 'SENSITIVE_PATTERN: '+n)
        require(not any(name in text.casefold() for name in names), 'PRIVATE_FACULTY_NAME: '+n)
        if path.suffix == '.json': json.loads(text)
        if path.suffix == '.py': ast.parse(text)
        check = subprocess.run(['git','-c','core.autocrlf=false','-c','core.whitespace=blank-at-eol,blank-at-eof,cr-at-eol',
            'diff','--no-index','--check','--','NUL',str(path)],cwd=ROOT,capture_output=True)
        require(check.returncode in (0,1) and not check.stdout and not check.stderr, 'WHITESPACE_FAILURE: '+n)
        if path != BASE/'manifest.json': artifacts[n],blobs[n] = sha(path),raw_blob(path)
    require(subprocess.run(['git','fsck','--no-reflogs'],cwd=ROOT,capture_output=True,
        env=dict(os.environ,GIT_OPTIONAL_LOCKS='0')).returncode == 0, 'GIT_INTEGRITY')
    attempts = [dict(path=p.relative_to(ROOT).as_posix(),selection=(d:=read(p))['selection'],exit_code=d['exit_code'],
        elapsed_seconds=d['elapsed_seconds']) for p in sorted(BASE.glob('*/command.json'))]
    return dict(schema='scheduling-first-accelerated-5-evidence-v1', recorded_at=datetime.now(ZoneInfo('Asia/Manila')).isoformat(),
        head=entry['head'],branch=entry['branch'],main=entry['main'],exact_checkpoint_inventory=paths,
        total_paths=len(paths),new_files=len(paths)-1,modified_existing_files=[MODIFIED],
        file_types=dict(Counter(Path(n).suffix for n in paths)),artifact_sha256=artifacts,proposed_raw_blob_oids=blobs,
        self_hash_excluded=True,attempts=attempts,
        tests=dict(Python=counts,distinct_Python_passes=sum(counts.values()),frontend_contracts=52,collection_count=10,
            TypeScript='PASS_EXISTING_REACT_PROJECT',production_build='PASS_EXISTING_REACT_PROJECT_WITH_WARNINGS',
            new_static_modules='NODE_CONTRACT_AND_ESLINT_VERIFIED_NOT_BROWSER_VERIFIED',focused_lint='PASS',
            source_identities='PASS',native_workers=0,physical_Windows_worker_exit_tests=0,Edge=0,
            actual_GA_HTTP='ASGI_COOKIE_CSRF_SQLITE_ORIGINAL_GA_IN_PROCESS',
            TCP_HTTP='READ_ONLY_CONTEXT_AND_ASSETS',fresh_process_metadata='PASS_NOT_NATIVE_RESUME'),
        preservation=dict(readable_baseline_verified=5896,authorized_modified_baseline_paths=1,baseline_paths_accounted_for=5897,
            academic_files=23,unrelated_tracked_modifications=11,unrelated_untracked_files=len(entry['untracked_files']),
            runtime_inventory=runtime,prior_artifact_references=prior_count,historical_source_supersession=superseded,
            native_release_sources_unchanged=native_sources,index_HEAD_main_config_unchanged=True,
            inaccessible_cache='backend/.pytest_cache',operator_attestation='UNAUTHENTICATED_NOT_PROMOTED',
            prospective_baseline='NOT_APPROVED_NOT_ADOPTED',full_preservation_qualification=False),
        privacy=dict(pattern_scan='PASS',private_name_local_comparison='PASS',fictional_records_only='PASS_REVIEWED',
            raw_checkpoint_RNG_credentials_or_private_keys_archived=False,limitations='Pattern scans cannot prove absence of every secret'),
        whitespace='PASS_CRLF_AWARE',git_integrity='PASS',institutional_database_operations=0,
        ACL_or_cache_changes=False,dependency_installations=0,staged=False,committed=False,pushed=False,deployed=False,
        production_admission='BLOCKED',institutional_promotion='BLOCKED',continuous_optimization='DISABLED',
        active_institutional_restore='BLOCKED',seven_day='NO_GO',native_and_browser_acceptance='BLOCKED_PRESERVATION',
        checkpoint_ready=False)


if __name__ == '__main__':
    if sys.argv[1:] == ['--plan']:
        paths = inventory()
        expected = {n:raw_blob(ROOT/n) for n in paths if (ROOT/n).exists() and n not in
                    {(BASE/'staging-plan.json').relative_to(ROOT).as_posix(),(BASE/'manifest.json').relative_to(ROOT).as_posix()}}
        with (BASE/'staging-plan.json').open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(dict(schema='a5-proposed-selective-checkpoint-v1',status='PROPOSAL_ONLY_NOT_AUTHORIZED_NOT_STAGED',
                branch=read(BASE/'entry.json')['branch'],exact_paths=paths,existing_file=MODIFIED,
                expected_raw_blobs_excluding_manifest_and_plan=expected,core_autocrlf=False,
                mixed_existing_changes=False,preservation_gate='UNRESOLVED_NO_CHECKPOINT_SIGNOFF'),stream,indent=2);stream.write('\n')
    else:
        require(sys.argv[1:] in ([],['--create']), 'UNSUPPORTED_ARGUMENT')
        doc = audit(); plan = read(BASE/'staging-plan.json')
        require(plan['exact_paths'] == doc['exact_checkpoint_inventory'], 'PLAN_INVENTORY_MISMATCH')
        for n,h in plan['expected_raw_blobs_excluding_manifest_and_plan'].items(): require(raw_blob(ROOT/n) == h, 'PLAN_BLOB_MISMATCH')
        if sys.argv[1:] == ['--create']:
            with (BASE/'manifest.json').open('x',encoding='utf-8',newline='\n') as stream: json.dump(doc,stream,indent=2);stream.write('\n')
        else:
            old=read(BASE/'manifest.json')
            for key in ['artifact_sha256','proposed_raw_blob_oids','exact_checkpoint_inventory','tests','preservation']:
                require(doc[key] == old[key], 'SEALED_MANIFEST_MISMATCH: '+key)
        print(json.dumps(dict(status='READABLE_PRESERVATION_PASS_FULL_GATE_UNRESOLVED',files=doc['total_paths'],
            artifacts=len(doc['artifact_sha256']),baseline_paths=5897,seven_day='NO_GO')))
