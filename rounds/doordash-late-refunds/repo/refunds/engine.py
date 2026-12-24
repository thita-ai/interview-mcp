class WorkflowEngine:
    def __init__(self, services):
        self.services = services

    def run(self, workflow, order_id):
        """Walk the workflow for one order and return a Result."""
        raise NotImplementedError
