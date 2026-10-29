"""Explicit formal paired runner. Refuses unfrozen human approvals before loading."""
import argparse
import json
from pathlib import Path
import uuid
import anyio
from tacticscopilot.integration.benchmark import check_frozen,run_abc,build_evaluation_configuration
from tacticscopilot.integration.workflow import FootballWorkflow
from tacticscopilot.integration.prototype_model import LocalModelProcess


def main():
    p=argparse.ArgumentParser()
    for name in ('manifest','configuration','output','model-python','foundation','adapter','corpus-root'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    manifest=json.loads(a.manifest.read_text(encoding='utf8'))
    config=json.loads(a.configuration.read_text(encoding='utf8'))
    check_frozen(manifest,config)
    if build_evaluation_configuration(a.corpus_root)!=config:p.error('Current implementation, corpus or model configuration differs from the frozen configuration')
    if a.output.exists():p.error('New private output root required; no overwrites or automatic retries')
    model=LocalModelProcess(a.model_python,a.foundation,a.adapter,a.output.parent/('abc-worker-'+uuid.uuid4().hex))
    try:
        workflow=FootballWorkflow(model=model,corpus_root=a.corpus_root,private_root=a.output.parent/('abc-images-'+uuid.uuid4().hex))
        report=anyio.run(run_abc,workflow,manifest,config,a.output)
        (a.output/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(json.dumps(report))
    finally:model.close()


if __name__=='__main__':main()
