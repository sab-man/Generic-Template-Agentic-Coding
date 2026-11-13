# Stack pack — springboot (back-end services)

Reference implementation: named in `.ai/project.md`. Shared stack context, if installed:
`.ai/contexts/<name>`.

## Baseline (adapt to the project, record changes as ADRs)

| Concern | Choice |
|---|---|
| Build | Maven wrapper (`./mvnw`) or Gradle wrapper, Java 21 LTS |
| Web | Spring Boot, REST controllers, DTOs separate from entities |
| Persistence | Spring Data JPA, schema migrations with Liquibase or Flyway, owned by the service |
| Tests | JUnit 5, Mockito, Testcontainers for integration tests |
| API docs | springdoc-openapi |
| Quality | Checkstyle or Spotless in CI |

## Reminders

- One owner per table; migrations ship with the code that needs them.
- Validate input at the boundary; check authorization server-side on every endpoint.
- Public JSON field naming is set once (e.g. `snake_case` via the Jackson naming strategy).
- N+1: use fetch joins or entity graphs before any list endpoint.

## Gotchas

- **springdoc and `get`/`is`**: a record component or getter whose raw name starts with `get` or `is`
  followed by a lowercase letter (`issueDate`) is published under its raw camelCase name, overriding
  the naming strategy (swagger-core #415). Give such members an explicit `@JsonProperty("issue_date")`.
- **OpenAPI enums**: an enum referenced as `#/components/schemas/…` by a DTO must also be registered
  in the OpenAPI configuration, or the reference stays unresolved.
- **YAML**: no `: ` (colon + space) in a plain scalar of the OpenAPI file — quote it or use a `>-` block.
- **`Map.of`** takes 10 pairs at most; use `Map.ofEntries(Map.entry(…))` beyond.
- **5xx logs**: never serialise the whole cause; log the class and a technical code, with no business
  or personal data.
- **Local JDK**: the machine's default `JAVA_HOME` may be older than the project's; the commands in
  `.ai/project.md` set it explicitly.
- **Stopping a process**: `pkill -f <pattern>` also kills the shell whose command line contains the
  pattern; use `pgrep -f "[s]pring-boot:run"`.

## Size — signal, not blocker

Heuristics (not an industry norm): file ~300 lines, alert at 500, method ≤ 50 lines. Use the
linter, set to warning: Checkstyle `FileLength` (max 500) and `MethodLength` (max 50,
`countEmpty=false`) at `severity="warning"`. Exempt: generated sources, migration changelogs,
large configurations; other exceptions in `.ai/project.md` "Size exceptions" with a reason.
CI (`tools/ci.py guard`) warns on touched files above 500 lines.

## Commands (fill `.ai/project.md`)

`./mvnw -q -pl <module> -am verify` · `./mvnw -pl <module> test -Dtest=<Class>` · `./mvnw spring-boot:run -pl <module>`
