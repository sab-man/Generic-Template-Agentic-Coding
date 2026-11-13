# References — the code agents imitate

> One line per concern: the file (or folder) that shows **the** way this project does it. Planners
> put these paths in "Reference to imitate"; implementers copy their structure, naming, error
> handling and tests. Greenfield: the walking skeleton creates the first ones and registers them here.
> A reference that turns out wrong is fixed here first, then imitated.

| Concern | Reference (path) | Why it is the reference |
|---|---|---|
| <e.g. HTTP endpoint with permission check> | `<path>` | <what to copy from it> |
| <e.g. persistence + migration> | `<path>` | |
| <e.g. screen with loading / empty / error states> | `<path>` | |
| <e.g. unit test citing a durable rule> | `<path>` | |
| <e.g. integration / e2e test> | `<path>` | |

UI/UX references by concern (design patterns, screens to mirror) can live next to this file
(`.ai/references/<concern>.md`); `flow-ui` reads the one that matches its task first.
