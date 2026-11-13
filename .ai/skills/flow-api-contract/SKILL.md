---
name: flow-api-contract
description: API and event contract rules — naming, backward compatibility, versioning, documented contracts. Use when adding or changing an endpoint, a DTO, a client, a topic or an event payload.
---

# API and event contracts

## HTTP

- One naming convention for public JSON fields (e.g. `snake_case`), set once per project.
- Changes are backward compatible unless the spec says otherwise: add fields, do not rename or
  remove; a new required request field needs a default or a new version.
- Clients reach services through the project's single entry point (gateway or API layer).
- Document the endpoint where the project documents its API (OpenAPI, README), in the same change.

## Events

- A topic or message type is a versioned contract with one owning producer; schemas live in one
  agreed place and change in the same delivery as the code.
- Never decide who consumes an event from its name: check the actual subscriptions.
- Emit events reliably (e.g. transactional outbox) rather than fire-and-forget after a commit.
