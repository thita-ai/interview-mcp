Support wants late order tickets handled without an agent. The starter has the shapes: a workflow, steps, an engine and
fake services, but the engine and the steps are stubs. Make the workflow in `workflows/late_order.txt` run: look up the
order, decide whether it is late, refund it in full if it is, and tell the customer. The README is the contract. The
visible tests are in `tests/`; don't change them, and add your own if you like. Failing services and duplicate tickets
come in a later part, and later parts add to this code. Nobody is expected to finish every part.
