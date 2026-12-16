---
name: flow-spec
description: How to write a spec with the developer — interview technique, testable acceptance criteria, data and permissions, out of scope. Use when drafting or reviewing docs/plans/*/spec.md.
---

# Writing a spec

## Interview

- Explore first (`flow-explorer`), ask second: never ask what the code can answer.
- At most 4 questions per round (the Claude Code question tool takes 4); each with your recommended answer, so "ok" is a valid reply.
- Always cover: users and permissions, business rules, data read/written and its owner, error cases,
  out of scope, how we will know it works.
- When the subject is new (a new product or module), also ask: problem and users, the 3–5 critical
  features, scale (users, data volume), quality attributes (performance, availability, security),
  integrations (other components, third parties), existing screens or products to take after, and
  what the developer is least sure about.
- For a new subject, look at what already exists (internal products, open-source tools) and why it
  falls short — public sources only; never send project code or data to a search. Run one
  inversion pass ("what would the worst version of this do?") to surface hidden assumptions.
- When an answer contradicts an earlier one, say so, and record the change and its reason in
  `decisions.md`.
- Cap the interview at 5 rounds. After that, write what you have, list the remaining gaps under
  open questions, and let the developer decide whether to continue.

## Screens (UI/UX)

When the work item adds or reshapes screens, offer mockups before the criteria are final (skill
`flow-mockup`): the developer accepts or declines, and a validated mockup becomes part of the spec.

## Ready to write

You can answer, without guessing: the problem and who has it; the users and their goal; what success
looks like, concretely; the constraints; the must-haves and what is out of scope; the assumptions
that could invalidate the work. If not, ask again.

## Split before you specify

Split into several work items (one spec each) when there are 5+ distinct capabilities, more than one
bounded context, or parts that different people will build in parallel. Write the split as a short
list in the first spec and get it approved before detailing the items.

## Acceptance criteria that work

- Observable: Given/When/Then, or a command and its expected output.
- One behaviour each; numbered `AC1…`; referenced by tasks and evidence.
- Include the unhappy paths: forbidden, invalid, empty, server error.
- Bad: "the page is user-friendly". Good: "AC4 — Given a user without `contract.read`, when they open
  /contracts, then they see the 403 screen and no contract API call is made."
- An unresolved decision is written inline as `[NEEDS CLARIFICATION: <question>]`, never silently
  assumed. A spec or plan with one left is not ready for approval.

## Precision — check before you present

- **Failure behaviour**: every criterion says what happens when it goes wrong, not just the happy path.
- **Validation**: explicit bounds and formats ("1–255 characters", "ISO 8601 date"), not "reasonable";
  every enum lists its values; required/optional and uniqueness stated.
- **States**: an entity with a status has its allowed transitions, and the refused ones.
- **Third parties and other components**: timeout, retry and fallback behaviour are stated.
- **Cross-cutting**: permission, logging (and what must never be logged), pagination, sorting,
  rate limits — said for each feature that needs them.
- **Consistency**: one name per concept; field names and types identical wherever they appear.

## Ambiguity hunt — last pass

Search the text for *appropriate, reasonable, as needed, etc., similar, fast, user-friendly, robust,
should, may, TBD*. Replace each with a testable statement, or turn it into a
`[NEEDS CLARIFICATION]`. "Should" becomes "must" or is marked optional.

## Red flags to raise with the developer

- Data written in another component's database (data ownership).
- A new event or a changed payload (public contract).
- A third-party API (third-party boundary).
- Personal data shown, exported or logged.
