from .cache import CachedClient
from .client import ModelError, Request, ServerError
from .graders import grade
from .pricing import cost_usd
from .results import CaseResult, RunSummary
from .template import MissingValue, render


def run_suite(config, cases, client, cache=None):
    if cache is not None:
        client = CachedClient(client, cache)
    results, spent = [], 0.0
    for case in cases:
        if config.max_cost_usd is not None and spent >= config.max_cost_usd:
            results.append(CaseResult(case.id, "skipped", detail="budget reached", tags=case.tags))
            continue
        result = run_case(config, case, client)
        spent += result.cost_usd
        results.append(result)
    return RunSummary(config.name, config.model, results)


def ask(client, request, max_retries):
    for attempt in range(max_retries + 1):
        try:
            return client.complete(request)
        except ServerError:
            if attempt == max_retries:
                raise


def run_case(config, case, client):
    output, cost = "", 0.0
    try:
        prompt = render(config.prompt, {**config.defaults, **case.vars})
        request = Request(config.model, config.system, prompt, config.temperature, config.max_tokens)
        completion = ask(client, request, config.max_retries)
        output, cost = completion.text, cost_usd(config.model, completion)
        passed, grading_cost = grade(output, case, config, client)
    except (ModelError, MissingValue) as error:
        return CaseResult(case.id, "error", output, cost, str(error), case.tags)
    return CaseResult(case.id, "passed" if passed else "failed", output, cost + grading_cost, tags=case.tags)
