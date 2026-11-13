# Evidence — T<n> <title>

- **Agent:** <flow-implementer | flow-ui | flow-qa>
- **Revision tested:** <commit hash the commands ran on>
- **CI run:** <link, once pushed — the CI result on the merge commit is the proof of record>
- **Acceptance criteria / rules covered:** <AC ids, R-… ids>

## Commands run

```text
$ <command>
<real output, trimmed to what proves the point>
```

## Checked by hand

- <state / scenario> — <result> — <screenshot path if any>

## Failed or flaky

- <what failed, and what was done about it — or "none">

## Not verified

- <what could not be checked, and why>

## Learnings

<!-- durable findings (convention, gotcha, root cause) and out-of-scope findings — or "none".
     The lead copies them to learnings.md; subagents never write that file. -->
- <finding>
