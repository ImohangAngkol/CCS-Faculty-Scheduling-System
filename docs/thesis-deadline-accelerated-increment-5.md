# Accelerated Increment 5 — isolated workflow integration and acceptance preparation

Inspected and tested November 23, 2026, Asia/Manila. Branch `wip/u5pf-experiment-exports`, HEAD `5d853eab433f934655086e45f2165aaec0af1e6d`; protected main `0dcc3e942d0b79c0e6358aa151208c014b307300`.

**Offline integration is verified; native, Edge and seven-day acceptance remain NO-GO.** The November 22 development target has passed. This increment does not establish a deployable or institutionally approved scheduler.

The prerequisite Increment 3 and 4 implementations, reports, manifests, failed attempts and original GA sources were reused. No native worker, Edge process, institutional database operation, prospective cache command, dependency installation or Git mutation was performed.

## Implemented integration

The separate native app factory now serves `/prototype/native` and an authenticated, read-only `/api/prototype/native-v1/context`. It remains absent from ordinary `main.py`. No production provider or executable launcher was installed.

The context projection queries the existing server-owned authority directories afresh. Administrator account role does not grant Chair review or coefficient authority. Faculty preference identities come from explicit self-scoped grants; the page cannot select an arbitrary faculty identity. Unscoped access fails closed. Capability hints do not replace authorization on any mutation. Context reads were tested not to create admissions, dispatch workers or change private store bytes.

The page connects existing, genuine APIs for:

1. Faculty preference revision submission and reload. A server-sourced template preserves the immutable faculty-priority input, including priorities other than one. Exact meeting-block editing remains explicitly unavailable under the existing qualification contract.
2. Chair approval of the existing eleven integer penalty coefficients. Workload targets, hard ceilings and original scoring equations are not editable here.
3. Sparse individual minimum revisions. Blank is unspecified, not a default 24-unit minimum. Soft target and eligible-unit upper bound are displayed separately.
4. Revision-bound input freezing and admission, with one explicit bounded segment request at a time. No automatic continuous execution loop exists.
5. Versioned run status, actual assignments, original fitness including zero, real generation history, minimum/hard-constraint qualification, provenance and supervision observations.
6. Compatible candidate comparison, Chair approval/rejection/revision requests, immutable prototype version history and faculty timetable refresh.
7. Native-contract JSON/CSV/text exports and explicit recovery/reconciliation requests.

The new frontend model recognizes the versioned native-adapter envelope rather than weakening the old offline Cycle model. In-process protocol results remain `OFFLINE_IN_PROCESS_TRANSPORT_NOT_NATIVE`, with physical exit and native verification false. Inconsistent native claims are rejected by contracts; server proofs remain authoritative.

Cookie sessions and CSRF use the existing API. Session restoration obtains a fresh server projection; run selection survives through the URL and durable backend data. Passwords and CSRF are not written to web storage. Safe DOM text rendering, bounded asset routes and CSP are used. Stale reads are invalidated on selection/account changes. An uncertain idempotent command retries the same body and nonce; a minimum CAS write without a nonce requires explicit reconciliation and reload. Cooperative Stop has its own idempotent control lane so it remains callable while a synchronous segment request is in flight. A Stop request is never presented as verified worker termination.

Browser interaction, accessibility behavior in an actual renderer, downloads through Edge and Windows process cancellation remain unverified. JSON preference and coefficient editors are functional contract editors, not a claim of polished production UI.

## Retained 60-second diagnostic

The original Increment 4 failure is preserved at [the initial core record](testing/scheduling-first-accelerated-4/20261116T193554965328+0800-core/command.json). Its `NATIVE_ORACLE_TIME_BUDGET` came from the explicitly in-process qualification transport, whose elapsed-time check occurs after the original batch returns. It was not evidence of a Windows supervisor killing a worker. The retained generation-one case was not rerun as a passing acceptance test or silently relabelled.

Two separate, owned empty-import probes recreated its broad-eligibility frozen fixture and initial RNG. Construction, initialization and exhaustive diagnostic assignments were outside the timed generation-one batch. A 20-second watchdog and 55-second outer diagnostic bound were used; neither the existing 60-second segment profile nor the 600-second guard was increased. No native process was launched.

| Measurement | Plain probe | Separately profiled probe |
|---|---:|---:|
| Initial population, separately measured | 1.242235 s | 1.183091 s |
| Generation-one batch elapsed | 19.849533 s | 20.023624 s |
| Process CPU | 19.343750 s | 19.484375 s |
| CPU/wall ratio | 0.9745 | 0.9731 |
| Outcome | Returned within diagnostic window | Censored at diagnostic window |
| Database connections during timed phase | 0 | 0 |

Evidence: [plain](testing/scheduling-first-accelerated-5/20261123T115659502957+0800-budget-plain/budget-plain.json), [profile](testing/scheduling-first-accelerated-5/20261123T115625441623+0800-budget-profile/budget-profile.json). These are single diagnostics, not distributions or native acceptance, and no speedup is claimed.

The measured path is CPU-heavy original crossover retry/copy work. `ga_service.py` has an outer child-attempt bound of `target_children * 20`; `Swap.py` is called with `max_attempts=100`. Each applicable inner attempt deep-copies the better parent's graph. The operator requires strict improvement over both parents. All four faculty allocations of this two-offering fixture score **450**, entirely from teaching-load balance under its captured coefficients. Equal scores cannot satisfy that gate. These four enumerated assignments are explicitly diagnostic witnesses, not GA-generated results or proof that all temporal schedules have the same score.

In the censored profile, seven crossover invocations and 669 fitness evaluations were observed. `copy.py` exclusive functions totalled 13.561074 seconds; the `deepcopy` function alone had 5.999929 exclusive seconds and 14,468,739 total recursive calls (1,503 primitive calls). These are partial, instrumented observations. Interruption leaves cumulative recursive profile values exceeding elapsed time; they must not be summed or interpreted as removable wall time. The exclusive copying measurements, source retry bounds and plateau witness explain substantial computational cost without such an inference.

The fixture also configures two six-unit minima against only six total offered units: a joint shortage of six units. Individual eligible-unit upper bounds alone do not detect that shared-pool impossibility. Existing generated-candidate qualification still prevents approval of minimum violations. No aggregate-preflight policy, early exit, copy sharing, scoring change or altered RNG path was introduced.

This evidence identifies crossover retry/copy cost in the reproduced path; it does **not** establish why the historical host exceeded 60 seconds while this plain batch returned in 19.85 seconds. Historical contention and instrumentation differences cannot be quantified retrospectively. Startup, input loading and database access do not explain the timed cost observed here. The retained performance limitation is unresolved for native deployment and larger fixtures. Short-circuiting ties or reducing retry counts would change RNG/operator behavior and requires a separately reviewed versioned design.

## Recovery and research readiness

Existing recovery contracts were exercised against unchanged implementation bytes: full population, best-ever chromosome, generation/next-generation, fitness history, RNG, bundle/configuration/scoring fingerprints, captured preferences, Chair coefficients, minima, codec versions, immutable ownership journal and tip witness. Lost acknowledgements, replay, duplicate dispatch, interrupted second attempts, corruption, stale inputs and incompatible checkpoints are covered by the executed groups below.

Cold **object graph** reconstruction and resume equivalence passed. A separately started Python process reopened and decoded exact checkpoint metadata without calling `Session.run`; this is read-only metadata acceptance, not a real worker restart/resume. Simulated transport proof and mocked PID tests are not Windows termination acceptance.

Limits were inspected, not raised:

| Boundary | Existing limit / consequence |
|---|---|
| Native adapter segment | 60 seconds, within the unchanged 600-second maximum guard |
| Captured prototype run | Admission deadline 600 seconds; accumulated budget 600 seconds |
| Worker resource profile | 768 MiB private commit; 60 user-CPU seconds; 5-second cleanup grace; CPU quota unqualified |
| Admission configuration | Population at most 8, captured generations at most 20 |
| Native checkpoint count | At most 8; `generations + 1 <= 8` checked before execution |
| Checkpoint storage | 8 MiB per raw checkpoint; 64 MiB cumulative checkpoints; no automatic deletion |
| Supervisor journal | 64 events, 4 MiB logical budget, database below 8 MiB |
| Exports | Existing bounded 256 KiB projection |

After independently qualifying preservation and resources, the smallest proposed acceptance pilot is one fictional owner/run, population 2, one generation, two checkpoint boundaries, the existing 60/600-second guards and default resource profile. That is a proposed bounded acceptance profile, not permission granted or a launched experiment.

Seven days cannot be obtained by repeated fresh admission. A later explicitly approved research contract needs a 604,800-second experiment horizon independent of each bounded worker, a pinned finite generation horizon, durable independent checkpoint/witness storage, journal/retention quotas, and measured restart/stop recovery. Existing deadlines, generation/count and storage quotas cannot simply be ignored. Frozen weights, preferences, minima, engine and RNG must remain bound throughout continuation.

Increment 3's newly rerun storage observation still measured approximately 1.18 MB per tiny checkpoint. At a hypothetical 600-second checkpoint cadence, 1,008 constant-size checkpoints alone would be about **1.11 GiB**; 1,008 times the present 8 MiB per-checkpoint cap is **7.875 GiB**, before duplicated result/history, inputs, journals and backup overhead. A 60-second cadence implies ten times as many checkpoints. These are conditional arithmetic projections, not seven-day capacity, throughput or retention qualification. Histories grow. No storage budget is certified sufficient. Keep existing records; do not rotate or delete history without a separate reviewed retention policy.

## Tests actually executed

All checks ran in newly owned fictional empty-import snapshots, with private SQLite, whitelisted child environments, bytecode disabled and pytest's cache provider disabled. Tests never use the inaccessible backend cache or institutional PostgreSQL. Earlier command records are retained; only final relevant successes contribute to counts.

| Category | Final result | Scope |
|---|---:|---|
| New context unit tests | 7 passed | Fresh grants, priority, revocation, no dispatch or storage changes |
| New API integration tests | 3 passed | ASGI end-to-end genuine GA plus loopback TCP read-only context/assets |
| Original GA parity | 5 passed | Legacy/bundle assignments, fitness, breakdown, history and RNG equality; continuation |
| Native-adapter offline recovery regressions | 6 passed | Genuine in-process protocol; no Windows worker |
| Increment 3 continuation regressions | 26 passed | Includes fresh-process read-only metadata; no native resume |
| Checkpoint/input integrity regressions | 12 passed | Corruption, stale/cross-run binding and frozen drift |
| Existing Cycle/API regressions | 5 passed | Includes actual 24-unit case, infeasible 24-vs-12 pre-dispatch rejection and approval prohibition |
| Total distinct selected Python cases | **64 passed** | Separate groups, not repository-wide green status |
| Frontend contracts | **52 passed**, 0 skipped | 20 new contracts and 32 existing contracts; actual API response/model parity included |
| TypeScript | PASS | Existing React project; does not type-check the new `.mjs` static console |
| Production build | PASS with warnings | Existing React entry; static console is served by FastAPI |
| Focused ESLint | PASS | New static modules and frontend tests |
| New test collection | 10 collected | Not added to pass count |
| Native subprocess / Windows exit / physical restart | **BLOCKED — not run** | Preservation authentication unresolved |
| Edge browser | **BLOCKED — not run** | No screenshots or browser claims |

The genuine API fixture's captured settings yield original fitness **450**, with a feasible three-unit Faculty 2 minimum. This is a different context from earlier historical 455.0 fixtures; scores are not compared across contexts. The parity group compared original and bundle paths directly rather than assuming a universal expected fitness. JSON/CSV/text outputs were checked against genuine stored protocol responses. The frozen/generated workflow record is [console-workflow.json](testing/scheduling-first-accelerated-5/20261123T120729181050+0800-api/console-workflow.json).

Two existing dependency deprecations were recorded: Starlette TestClient's httpx bridge and its AnyIO portal alias. Build warnings concern an existing static/dynamic import combination and a large existing bundle. No dependencies, code splitting or unrelated cleanup were changed. Historical U5P-F/U5O/U5P-A/U5P-C and Increment 4 failures remain historical; this is not a claim of a fully green repository-wide suite.

## Preservation and exact scope

Entry readable baseline: **5,897 paths**. Exactly one previously baselined file is intentionally modified: `backend/routers/prototype_native.py`, adding context and fixed static routes only. Other **5,896** baselined paths must match. The old router hash is verified against the unchanged HEAD object for historical references, while its new hash is separately recorded; no old manifest is rewritten to claim unchanged source bytes.

The audit covers all 23 academic paths, both protected JSON files in their original local state, GA/model/operator/scoring/RNG sources, migrations, notebooks, old schedules, Saved Best, checkpoints and prior evidence. Ignored historical runtime roots are explicitly enumerated with exact membership: `backend/run_checkpoints`, `backend/saved_chromosomes`, `backend/constrained_runs_v2`, `backend/run_input_receipts_v1`, and any dated backend/notebook runtime directories. Dependencies/build directories are excluded. The **11** unrelated tracked modifications and **972** unrelated untracked files observed at entry are preserved; older user-reported counts are not substituted for this inspection.

**Full historical preservation qualification remains false.** `backend/.pytest_cache` has an established access limitation. Its owner attestation remains unauthenticated; it was not silently adopted. No repeated ACL probes, permission changes or prospective baseline execution occurred. A prospective baseline would establish only its explicitly approved forward scope, not repair missing historical authentication automatically. No exception from U5P-D was reused.

Resource samples were read-only: initial 3.652 GiB available RAM / 59.64 GiB disk; final **4.805 GiB RAM / 59.15 GiB disk**. The RAM gate passed at those instants; it is not a durable guarantee. Preservation still blocks native/Edge even with adequate RAM. No unrelated process was stopped.

The exact **48-path** proposal comprises **1 modified existing file and 47 new files**: 7 Python, 34 JSON, 4 JavaScript modules/tests, 1 HTML, 1 CSS and this Markdown report. It is listed exhaustively in [staging-plan.json](testing/scheduling-first-accelerated-5/staging-plan.json) and [manifest.json](testing/scheduling-first-accelerated-5/manifest.json), with 47 non-self artifact SHA-256 values and raw Git blob identities. No staging occurred. The proposal is not a qualified milestone checkpoint or authorization to commit.

Implementation/test files:

- `backend/routers/prototype_native.py` — only existing-file change.
- `backend/services/prototype_console_context.py`.
- `backend/tests/test_prototype_console.py`.
- `backend/tests/test_prototype_console_api.py`.
- `frontend/src/prototypeNative/{index.html,style.css,model.mjs,client.mjs,console.mjs}`.
- `frontend/tests/prototypeNative.test.mjs`.
- `docs/testing/scheduling-first-accelerated-5/{budget_probe.py,run_checks.py,audit_evidence.py}`.

The remaining files are the immutable command/diagnostic/workflow/recovery evidence, entry/baseline/resource records, staging proposal, manifest and this report. Privacy scans examine credential patterns and compare private faculty names locally without exporting them. Raw checkpoints, RNG states, passwords, cookies, CSRF values, private bootstrap keys and databases are not archived. Scanning cannot prove absence of every possible secret. The seal verifies JSON/Python syntax, CRLF-aware whitespace, Git integrity, raw blobs, final tested source identities and preservation before creation, then independently rechecks the sealed manifest.

## Reproduction and next critical path

From the repository root in normal PowerShell, the safe offline checks are:

```powershell
.\.venv\Scripts\python.exe -B docs/testing/scheduling-first-accelerated-5/run_checks.py core api
.\.venv\Scripts\python.exe -B docs/testing/scheduling-first-accelerated-5/run_checks.py parity recovery inc3 integrity regressions
.\.venv\Scripts\python.exe -B docs/testing/scheduling-first-accelerated-5/run_checks.py frontend types build lint
.\.venv\Scripts\python.exe -B docs/testing/scheduling-first-accelerated-5/audit_evidence.py
```

Optional bounded diagnostics, not native acceptance:

```powershell
.\.venv\Scripts\python.exe -B docs/testing/scheduling-first-accelerated-5/run_checks.py budget-profile budget-plain
```

New executions append timestamped evidence and therefore require a new reviewed manifest/addendum; do not rewrite the old seal to hide new attempts. Do not invoke backend pytest directly against this checkout or execute the prospective cache command through these instructions.

The shortest next increment is preservation authentication followed by one bounded native pilot, physical interrupted-write/exit/restart acceptance, then the real Edge workflow. The operator must explicitly approve an acceptable current-cache verification contract and independently verifiable origin (or authorize the proposed forward-baseline procedure with its limited scope); no such approval was received here. A trusted server preservation provider must then be configured and RAM/disk freshly rechecked before worker dispatch. Seven-day lifetime, generation, storage and recovery policies require a separate explicit versioned contract and measured qualification. No mathematical extension is proposed for integration in this increment.

**Production admission BLOCKED. Institutional promotion BLOCKED. Institutional Continuous Optimization DISABLED. Active institutional restore BLOCKED. Seven-day experiment NO-GO.**
