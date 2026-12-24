"""Each grader returns (passed, cost_usd)."""
import json

from .client import Request
from .pricing import cost_usd

JUDGE_PROMPT = "Does the answer meet the rule? Reply yes or no.\nRule: {rule}\nAnswer: {answer}"


def exact(output, case, config, client):
    return output.strip().lower() == case.expected.strip().lower(), 0.0


def contains(output, case, config, client):
    return case.expected.lower() in output.lower(), 0.0


def not_contains(output, case, config, client):
    banned = config.grader.get("words", [])
    return not any(word.lower() in output.lower() for word in banned), 0.0


def json_field(output, case, config, client):
    try:
        value = json.loads(output)[config.grader["field"]]
    except (ValueError, KeyError, TypeError):
        return False, 0.0
    return str(value) == case.expected, 0.0


def llm_judge(output, case, config, client):
    prompt = JUDGE_PROMPT.format(rule=case.expected, answer=output)
    completion = client.complete(Request(config.judge_model, "", prompt, 0.0, 5))
    return completion.text.strip().lower().startswith("yes"), cost_usd(config.judge_model, completion)


GRADERS = {f.__name__: f for f in (exact, contains, not_contains, json_field, llm_judge)}


def grade(output, case, config, client):
    return GRADERS[config.grader["type"]](output, case, config, client)
