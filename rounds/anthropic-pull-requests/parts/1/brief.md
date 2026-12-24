You've joined the team that owns `evalbench`, a small tool that tests prompts against a model before they ship. Start with
`README.md`. Four pull requests are open in `pull_requests/`, each with a description and a diff. The code in your folder
is main with pull request 2 applied. The diffs for 1, 3 and 4 are against main and are not applied.

1. **Review all four.** For each, work out what it is for, then log every problem you find: pull request number, file, line
   in the new version of the file (as the diff numbers it, before your own edits), what goes wrong and how bad it is.
   `blocker` means it must not merge like this, `major` means fix before merging, `minor` means it can follow.
2. **Improve pull request 2.** Change the code so that it does what its description says and keeps to the README and the docs, and add tests for it. Keep the
   names `run_suite(config, cases, client, cache=None)`, `ResponseCache(directory)` and the `--cache` and `--cache-dir`
   options. Only your changes to pull request 2 are tested.

When you submit, give a verdict on each of the four pull requests as it was opened, in order from 1 to 4: `approve` if you
would merge it as it is, `request changes` if not.
