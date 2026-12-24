from .engine import WorkflowEngine
from .workflow import Workflow


def handle_late_order(order_id, services, workflow):
    return WorkflowEngine(services).run(Workflow.from_text(workflow), order_id)
