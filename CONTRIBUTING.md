# Contributing

New rounds, fixes and bug reports are welcome. [AUTHORING.md](AUTHORING.md) explains how to build a round.

The most useful report we can get is a message that made your AI give too much away. Please include the message, your editor and the model.

## Before you open a pull request

1. Run the checks for what you changed: `uv run --with "mcp<2" --with pytest python tests/test_rounds.py your-round-id`, and the other files in `tests/` if you changed the tool.
2. Write your own code and wording. Never copy a live assessment, or anything you agreed to keep private.
3. Add this line to the pull request: `I agree to the contributor terms in CONTRIBUTING.md.`

## Contributor terms

By adding that line, you agree to this:

1. You wrote the contribution, or you have the right to give it to us on these terms.
2. You keep the copyright in it.
3. You give Thita.ai a permanent, worldwide, free licence, which can't be taken back, to use, change, publish and sublicense it, including under other licences and in Thita's paid products. This covers any patents you hold that your contribution would need.
4. Your contribution is also published here under this project's licences, so everybody else gets it on those terms too.
5. You give it as it is, without a warranty.

Why we ask: Thita runs the paid side of these rounds from the same code. Without this, we couldn't use your fix there.
