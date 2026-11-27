"""Start the local demo after authenticating BM25 and loading the pinned worker."""
import sys
import uuid
from pathlib import Path

from tacticscopilot.ai.literature_evidence_adapter import TrustedLiteratureCorpus
from tacticscopilot.demo_tools import create_demo_football_tools
from tacticscopilot.integration.prototype_model import LocalModelProcess
from tacticscopilot.integration.workflow import FootballWorkflow
from tacticscopilot.web import Prototype, make_server


def main(model_python, foundation, adapter, corpus_root, runtime):
    def start_worker():
        return LocalModelProcess(model_python, foundation, adapter,
                                 runtime / f'worker-{uuid.uuid4().hex}')

    workflow = FootballWorkflow(service=create_demo_football_tools(),
                                private_root=runtime, corpus_root=corpus_root)
    app = Prototype(workflow, start_worker)
    try:
        with make_server(8765, app) as server:
            result = TrustedLiteratureCorpus(corpus_root).search(
                'defensive transition compactness', 'BM25', 3)
            if result['status'] != 'MATCH' or not result['results']:
                raise RuntimeError('Authenticated BM25 startup check did not return citations.')
            print(f"Authenticated BM25 ready ({len(result['results'])} probe results).")

            workflow.model = start_worker()
            print('Local model ready for research use.')
            print('TacticsCopilot is ready at http://127.0.0.1:8765 (Ctrl+C to stop).')
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.close()


if __name__ == '__main__':
    main(*(Path(value) for value in sys.argv[1:]))
