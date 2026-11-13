---
name: flow-test-integrity
description: Rules that make tests and implementations real — tests that can fail, no vacuous assertions, no mocked subject, stubs count as missing, unwired code, flaky means failed. Use when writing, running or reviewing tests, and before reporting any task as done.
---

# Test integrity

A test is evidence only if it can fail. A function is implemented only if it does the work.

## Tests

- Derive tests from the acceptance criteria and durable rules, before or with the code, never from
  what the code happens to do. Each criterion in scope has at least one test or QA scenario.
- Every test can fail. Not accepted as tests: `assert True`, a test without an assertion, an empty
  body, `pass`, a snapshot nobody read, an assertion on the value a mock was told to return.
- Mock the boundaries (network, clock, third parties, another component), never the subject under
  test. A test where the code under test is itself mocked proves nothing.
- **Prove it can fail** for each test that carries a criterion of a sensitive task (permission,
  isolation, migration, contract, money, state transition): break the line it guards (invert the
  check, remove the guard), run it, see it red, restore, see it green. Write the red run in the
  evidence. This takes a minute and catches most vacuous tests.
- Cover the unhappy paths the criterion implies: invalid input, missing permission, empty data,
  repeated or concurrent action, dependency failure, every refused state transition.
- A flaky or skipped test is a failure until explained. Never delete, skip, loosen an assertion or
  raise a timeout to make a check pass; report the test instead.
- Coverage is a signal, not a goal: a project threshold (in `.ai/project.md`) must be met, but 100 %
  of lines with vacuous assertions is still zero evidence.

## Implementation

- A stub is **missing**, not partial: `pass`, `...`, `raise NotImplementedError`, `TODO`, a hard-coded
  return value that makes a test pass, an empty handler, a catch that swallows the error.
- Wiring is part of the task: a function, route, handler, listener, migration, i18n key or component
  that nothing registers, mounts, calls or renders is not delivered. Check it from the caller side
  (router, DI container, menu, consumer), with the code graph or `rg`.
- No debug leftovers (prints, `console.log`, commented-out code, disabled checks, local URLs).

## Before saying "done"

For each criterion in scope, write the line `AC<n> → code path:line → test name → result`. A criterion
without all four is not done; say which part is missing instead of reporting success.
