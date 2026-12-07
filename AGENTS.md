# AGENTS.md

Guidance for agents working in this repo. These rules come from direct maintainer
feedback — follow them instead of defaulting to common Python conventions.

## Project

`gitlab2ghcr` migrates images and tags from a GitLab Container Registry to GitHub
Container Registry (ghcr.io). GitLab is always the source, ghcr.io the destination.

## Commands

```bash
uv sync                      # create .venv, install from uv.lock
uv run src/gitlab2ghcr.py    # run the CLI
uv add <package>             # add a dependency
uv run black src/            # format
```

This is a **non-packaged** uv project (`[tool.uv] package = false`). There is no
console script and no `src/<package>/__init__.py` — run files by path.

## Layout

```
src/
├── gitlab2ghcr.py   # entry point: reads env, calls gitlab/utils, catches errors
├── gitlab.py        # GitLab registry API client (source)
├── github.py        # GHCR/GitHub Packages API client (destination)
├── utils.py         # env config + table output
├── models.py        # pydantic models for API responses
└── exceptions.py    # user-facing error types
```

**Keep `src/` flat — no subfolders.** This is why the project is non-packaged: uv's
build backend requires a package directory, and the flat layout wins over packaging.
Modules import each other by name (`from gitlab import list_repositories`), since
`src/` is on `sys.path` when a file there is run.

## Code style

- **Simple over clever. Do not over-engineer.** No abstraction, base class, factory,
  or config object until something concrete needs it.
- **Few comments.** Code should explain itself through naming. Add a comment only for
  something genuinely non-obvious, never to restate what the next line does.
- **One-line docstrings, and only where the name isn't enough.** Skip the docstring on
  a function whose body is three obvious lines. No parameter/return sections.
- **No module-level docstring.** Don't open a file with a one-liner describing what the
  module is for — the filename and its contents already say that.
- Keep functions short and flat. Prefer a few plain functions over classes.
- Short local names are fine in a three-line scope (`w`, `h`, `r`); use full words at
  module scope and in signatures.
- **Import names directly, don't qualify through the module.** Write
  `from requests import RequestException, get` and use `RequestException`, not
  `import requests` and `requests.RequestException`. Same for local modules:
  `from exceptions import ProjectNotFound`, `from models import Repository`. Wrap long
  import lists in parentheses. If a direct import would shadow a local name, rename the
  local one — `utils.fetch` is named that because `get` is imported from `requests`.

## Configuration

Config lives in environment variables, loaded from a git-ignored `.env`:

| Variable | Description |
| --- | --- |
| `GITLAB_URL` | GitLab instance, e.g. `https://gitlab.com` |
| `GITLAB_TOKEN` | PAT with `read_api`, `read_registry` |
| `GITLAB_REGISTRY` | Registry host, e.g. `registry.gitlab.com` |
| `GITLAB_PROJECT` | Source project path, e.g. `my-group/my-project` |
| `GITHUB_REGISTRY` | Defaults to `ghcr.io` |
| `GITHUB_OWNER` | GitHub user or org owning the packages |
| `GITHUB_TOKEN` | Classic PAT with `write:packages`, `read:packages` |

**Inject config; don't read it.** Functions that do work take their config as
parameters. Only the entry point calls `env()`:

```python
# good
def list_repositories(gitlab_url, token, project): ...

# bad — the function now owns config lookup
def list_repositories(project=None):
    gitlab_url = env("GITLAB_URL")
```

`load_dotenv()` runs once at import in `utils.py`; values already exported in the
shell take precedence over `.env`. When adding a variable, add it to `.env.example`
(committed, uses `export` syntax) and the README table. Never commit `.env`, never
print a token value.

## Errors

Every expected failure raises a subclass of `exceptions.Gitlab2GhcrError`. The entry
point catches that base class and exits with `Error: <message>` — no traceback.

- Exception messages are **user-facing**: say what went wrong and what to do about it.
- Build the message inside the exception's `__init__` when it's always the same shape,
  so call sites stay one-liners (`raise exceptions.ProjectNotFound(project)`).
- Don't interpolate a raw library exception into a message — urllib3 errors are
  paragraphs long. Include the class name and chain with `raise ... from error`.
- Map HTTP status codes to specific types (401/403, 404, other) rather than letting
  `raise_for_status()` surface.
- `utils.fetch(url, headers, params, registry, env_hint, not_found)` holds the GET +
  status-code mapping shared by `gitlab.py` and `github.py`. `registry` and `env_hint`
  fill in the per-registry wording; `not_found` is the exception instance to raise on a
  404 (e.g. `ProjectNotFound(project)`, `OwnerNotFound(owner)`) since the two registries
  disagree on what's missing when a request 404s.

## Models

API responses are parsed into pydantic models in `models.py`.

- **Model the real response, not a guess.** Probe the live API and model the fields it
  actually returns before writing or changing a model.
- Required only for fields the API always sends; everything else gets a default.
- Small convenience properties (e.g. `Repository.tag_names`) belong on the model.
- GitLab's registry API returns tags inline with each repository; GHCR doesn't —
  `github.list_images` fetches each package's versions separately and flattens their
  `metadata.container.tags` onto `Package.tags`.

GitLab paginates with an `x-next-page` response header; GitHub does not — page until a
response returns fewer than `per_page` items instead of trusting a header.

## Output

Terminal tables go through `print_table(headers, rows)` in `utils.py`, which pads columns to
equal width. Truncate long cells — some repos have 26 commit-SHA tags and will stretch
a table to a thousand characters. Show the first few plus `+N more`, and keep the exact
count in its own column.

## Verifying changes

Run `uv run black src/` before reporting done — it formats in place and exits clean.

The maintainer's credentials are in `.env`, so run the real thing:

```bash
uv run src/gitlab2ghcr.py
```

Also exercise the error paths with inline overrides before reporting done:

```bash
GITLAB_TOKEN=glpat-bogus uv run src/gitlab2ghcr.py        # AuthenticationError
GITLAB_PROJECT=no/such/project uv run src/gitlab2ghcr.py  # ProjectNotFound
GITLAB_URL=https://gitlab.invalid uv run src/gitlab2ghcr.py  # RegistryAPIError
```

`MissingConfig` only fires when a key is in neither the shell nor `.env` — to test it,
copy `src/*.py` to a directory with no `.env` above it and run from there.

There is no test suite yet. Don't add one unless asked.
