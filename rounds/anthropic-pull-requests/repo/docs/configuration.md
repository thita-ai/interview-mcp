# Configuration

A config is one JSON object. A setting that isn't listed here is an error, so typos don't pass silently.

| Setting | Default | Meaning |
|---|---|---|
| `name` | required | Shown at the top of the report |
| `model` | required | `large` or `mini` |
| `prompt` | required | `{name}` is filled from the case, then from `defaults`. A missing value is an error for that case |
| `system` | empty | System prompt |
| `temperature`, `max_tokens` | 0.0, 256 | Passed to the model |
| `defaults` | `{}` | Values for cases that don't give their own |
| `grader` | `exact` | See below |
| `judge_model` | `mini` | Model used by `llm_judge` |
| `max_cost_usd` | none | Most to pay the provider in one run. Once that much has been paid, no new case starts |
| `max_retries` | 2 | Retries for a request that fails for a temporary reason |
| `dataset` | required | Path to the cases |

## Graders

| `type` | Passes when |
|---|---|
| `exact` | the answer equals `expected`, ignoring case and surrounding space |
| `contains` | `expected` appears in the answer |
| `not_contains` | none of `words` appear |
| `json_field` | the answer is JSON and its `field` equals `expected` |
| `llm_judge` | `judge_model` agrees the answer meets the rule in `expected` |
