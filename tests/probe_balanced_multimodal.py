"""Capture the sealed three-update technical probe's complete resource trace.

This wrapper adds telemetry only. It uses the unchanged frozen execution code,
reservation ledger, controls, optimizer, loss mask and resource stops.
"""
import argparse
import json
import time
from prepare_balanced_multimodal import AREA,seal
from run_balanced_multimodal import Runtime,probe


def main(alias):
    rt=Runtime(alias)
    start=time.monotonic()
    try:
        rt.load()
        probe(rt)
    finally:
        rt.stop.set()
        samples=rt.samples
        result={'alias':alias,'seconds':time.monotonic()-start,
                'scope':'COMPLETE_PROBE_PROCESS_INCLUDING_LOAD;ONE_SECOND_SAMPLES',
                'samples':samples,'new_optimizer_budget':3,
                'maximum_temperature_c':max((s['temperature_c'] for s in samples),default=None),
                'maximum_gpu_used_mib':max((s['gpu_used_mib'] for s in samples),default=None),
                'minimum_gpu_free_mib':min((s['gpu_free_mib'] for s in samples),default=None),
                'minimum_available_ram_bytes':min((s['available_ram_bytes'] for s in samples),default=None)}
        record=seal(AREA/(alias+'-probe-telemetry.json'),result,'telemetry_id')
        print(json.dumps({'probe_telemetry':alias,'telemetry_id':record['telemetry_id']}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('alias',choices=['internvl','qwen'])
    main(p.parse_args().alias)
