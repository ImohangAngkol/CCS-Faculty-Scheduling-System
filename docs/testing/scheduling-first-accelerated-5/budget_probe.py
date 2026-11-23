"""Bounded, non-native CPython batch diagnostic. No Windows worker or browser.

The watchdog INTERRUPTS this diagnostic; it does not optimize/rewrite the GA.
No raw checkpoint, model graph, RNG tuple or private protocol is exported.
"""
import _thread
import base64
from contextlib import redirect_stdout, redirect_stderr
import cProfile
import ctypes
from datetime import datetime
import io
import itertools
import json
from pathlib import Path
import pstats
import random
import sqlite3
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'backend'))
from services.ga_worker_contract import fictional_source, VERSION, implementation
fictional_source()


class Discard:
    def write(self, value): return len(value)
    def flush(self): pass


def label(filename, name, line):
    path=Path(filename)
    try: relative=path.resolve().relative_to(ROOT).as_posix()
    except ValueError: relative=path.name
    return relative+':'+str(line)+':'+name


def main():
    mode=sys.argv[1];assert mode in {'profile','plain'}
    target=Path(sys.argv[2]);assert target.is_dir()
    from services.ga_worker_child import batch
    from services.ga_bundle_optimizer import Session
    from services.ga_input_bundle import InputBundle
    from tests.test_prototype_cycle import create,admit
    from tests.test_prototype_workload import PRINCIPAL,change
    from services.ga_checkpoint_service import rng_to_json
    before_rng=random.getstate()
    with redirect_stdout(Discard()),redirect_stderr(Discard()):
        cycle=create(2,False);cycle.inputs.workload.save(PRINCIPAL,change(**{'1':6,'2':6}))
        view,_=admit(cycle);run=view['run_id']
        with cycle.db() as db:
            admission,row,control,segments=cycle._read(db,run,PRINCIPAL.user_id)
            request=dict(contract=VERSION,implementation=implementation(),run=admission['optimizer_run_id'],
                bundle=base64.b64encode(row['bundle']).decode(),bundle_hash=admission['bundle_fingerprint'],
                rng=json.loads(row['rng']),checkpoint=None,inner_hash=None,sequence=0,inner_parent=None,target=0)
        started=time.perf_counter();initial=batch(request);initial_seconds=time.perf_counter()-started
        request.update(checkpoint=initial['inner'],inner_hash=initial['inner_hash'],sequence=initial['sequence'],
            inner_parent=initial['inner_parent'],target=1)
        bundle=InputBundle.from_bytes(bytes(row['bundle']),admission['optimizer_run_id'],admission['bundle_fingerprint'])
        from services.chromosome_service import payload_to_chromosome
        from genetic_algorithm.operators.FitnessFunction import faculty_preference_fitness
        from genetic_algorithm.utils.FrozenInputs import scoring_inputs
        data=bundle.materialize(bundle.run_id);subjects,faculty,rooms=data['templates']
        keys=sorted(str(s.number)+'::'+str(s.section.code) for s in subjects)
        rows=[];token=scoring_inputs.set(data['scoring_context'])
        try:
            for assignment in itertools.product([1,2],repeat=2):
                schedule=[dict(r) for r in initial['projection']['schedule']]
                mapping={(str(s.number),str(s.section.code)):assignment[i] for i,s in enumerate(subjects)}
                for r in schedule:r['faculty']=str(mapping[(r['subject'],r['section'])])
                candidate=payload_to_chromosome(dict(format='ccs-ga-chromosome',version=1,best_fitness=0,
                    subject_keys=keys,schedule=schedule),*data['templates'])
                score,breakdown=faculty_preference_fitness(candidate,data['legacy_preferences'],return_breakdown=True)
                loads={code:sum(s.credit_units for s in candidate if s.assigned_faculty.code==code) for code in [1,2]}
                rows.append(dict(assignment=list(assignment),teaching_units=loads,fitness=score,breakdown=breakdown,
                    classification='EXHAUSTIVE_FICTIONAL_ASSIGNMENT_DIAGNOSTIC_NOT_GA_OUTPUT'))
        finally:scoring_inputs.reset(token)
    # All construction, initial generation and exhaustive witnesses are outside
    # the separately timed generation1 phase below.
    profile=cProfile.Profile();stop=threading.Event();tick=time.perf_counter();cpu=time.process_time();phase_limit=20
    sql_calls=[];original_connect=sqlite3.connect
    def no_sql(*a,**k):sql_calls.append(True);raise RuntimeError('TIMED_DIAGNOSTIC_DATABASE_ACCESS_FORBIDDEN')
    def watchdog():
        if not stop.wait(phase_limit):_thread.interrupt_main()
    guard=threading.Thread(target=watchdog,daemon=True);guard.start();sqlite3.connect=no_sql
    outcome='NOT_STARTED';error=None
    try:
        with redirect_stdout(Discard()),redirect_stderr(Discard()):
            if mode=='profile':profile.enable()
            batch(request)
            outcome='COMPLETED_WITHIN_DIAGNOSTIC_WINDOW'
    except KeyboardInterrupt:
        outcome='CENSORED_AT_DIAGNOSTIC_WINDOW_NOT_A_GA_PASS'
    except Exception as exc:
        outcome='DIAGNOSTIC_EXCEPTION';error=type(exc).__name__
    finally:
        profile.disable();stop.set();guard.join(1);sqlite3.connect=original_connect
    wall,used_cpu=time.perf_counter()-tick,time.process_time()-cpu
    stats=pstats.Stats(profile).stats if mode=='profile' else {}
    functions=[dict(function=label(filename,name,line),primitive_calls=cc,total_calls=nc,
        exclusive_seconds=tt,cumulative_seconds=ct) for (filename,line,name),(cc,nc,tt,ct,callers) in stats.items()]
    record=dict(schema='a5-bounded-nonnative-budget-probe-v1',mode=mode,outcome=outcome,error_type=error,
        initial_population_seconds=initial_seconds,generation1_wall_seconds=wall,generation1_CPU_seconds=used_cpu,
        CPU_to_wall_ratio=used_cpu/wall if wall else None,diagnostic_window_seconds=phase_limit,
        original_worker_segment_guard_unchanged_seconds=60,worker_maximum_guard_unchanged_seconds=600,
        profiling_overhead_present=mode=='profile',SQL_connections_during_timed_phase=len(sql_calls),
        offered_units=6,configured_minimum_total=12,aggregate_minimum_shortage=6,
        initial_original_fitness=initial['projection']['best_fitness'],initial_history=initial['projection']['history'],
        exhaustive_diagnostic=rows,top_exclusive=sorted(functions,key=lambda r:r['exclusive_seconds'],reverse=True)[:25],
        top_cumulative=sorted(functions,key=lambda r:r['cumulative_seconds'],reverse=True)[:25],
        crossover_functions=[r for r in functions if 'create_child_by_faculty_swap' in r['function']],
        deepcopy_functions=[r for r in functions if ':deepcopy' in r['function']],
        exclusive_groups_seconds={group:sum(r['exclusive_seconds'] for r in functions if needle in r['function'])
            for group,needle in [('deepcopy_file','copy.py:'),('fitness_module','FitnessFunction.py:'),
                                 ('crossover_module','operators/Swap.py:'),('checkpoint_module','ga_bundle_checkpoint.py:'),
                                 ('publication_validation','ga_publication_service.py:')]},
        classification='ISOLATED_CPYTHON_IN_PROCESS_DIAGNOSTIC_NOT_NATIVE_ACCEPTANCE',native_workers=0,Edge=0,
        original_global_RNG_unchanged=random.getstate()==before_rng,raw_checkpoint_or_RNG_exported=False,
        source_locations=dict(outer_retry='backend/services/ga_service.py:701',inner_retry='backend/genetic_algorithm/operators/Swap.py:410'))
    with (target/('budget-'+mode+'.json')).open('x',encoding='utf-8') as stream:json.dump(record,stream,indent=2);stream.write('\n')
    print(json.dumps(dict(mode=mode,outcome=outcome,wall_seconds=wall,CPU_seconds=used_cpu,sql_calls=len(sql_calls),native_workers=0)))
    return 0 if not error else 1


if __name__=='__main__':raise SystemExit(main())
