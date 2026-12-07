# gitlab2ghcr

Utility tool to migrate images and tags from GitLab Container Registry to GitHub Container Registry (ghcr.io).

## Requirements

- [uv](https://docs.astral.sh/uv/) (`brew install uv`)
- Python 3.12+ (uv will fetch it if missing)
- [skopeo](https://github.com/podman-container-tools/skopeo) available on `PATH`, to copy images between
  registries without a local pull — this also preserves multi-arch manifest lists, which
  `docker pull`/`push` would silently flatten to your host's platform. Install it with:

  ```bash
  brew install skopeo                 # macOS
  sudo apt-get install skopeo         # Debian/Ubuntu
  sudo dnf install skopeo             # Fedora/RHEL
  ```

  Other platforms: see skopeo's [install docs](https://github.com/podman-container-tools/skopeo/blob/main/install.md).

## Setup

```bash
git clone https://github.com/ashishpatel16/gitlab2ghcr.git
cd gitlab2ghcr
uv sync
```

`uv sync` creates `.venv` and installs the dependencies pinned in `uv.lock`.

## Configuration

Copy the template and fill in your own values:

```bash
cp .env.example .env
```

| Variable | Required | Description |
| --- | --- | --- |
| `GITLAB_URL` | yes | GitLab instance URL, e.g. `https://gitlab.com` or your self-hosted URL |
| `GITLAB_TOKEN` | yes | GitLab personal access token with `read_api` and `read_registry` scopes |
| `GITLAB_PROJECT` | yes | Source project path, e.g. `my-group/my-project` |
| `GITHUB_REGISTRY` | no | Defaults to `ghcr.io` |
| `GITHUB_OWNER` | yes | GitHub user or org that will own the migrated packages |
| `GITHUB_TOKEN` | yes | GitHub classic PAT with `write:packages` and `read:packages` scopes |

`.env` is git-ignored — never commit real tokens. The script loads `.env` automatically,
so no `source` step is needed. Variables already exported in your shell take precedence
over the file, so you can also override a single run inline:

```bash
export GITLAB_URL="https://gitlab.com"      # or your self-hosted URL
export GITLAB_TOKEN="glpat-xxxxxxxxxxxx"
```

## Usage

Running the CLI migrates everything: it lists every repository/tag in `GITLAB_PROJECT`,
lists what already exists in `GITHUB_OWNER`'s GHCR packages, then copies every tag across
with `skopeo` (overwriting tags that already exist) and verifies each copy landed:

```bash
uv run src/gitlab2ghcr.py
```

```
ID    REPOSITORY                  TAGS  TAG NAMES
----  --------------------------  ----  -------------------------------
1     my-group/my-project/api     26    1cd1a033, 2616611f, dev, +23 more
42    my-group/my-project/worker  0     -

2 repositories
...                                          # GHCR's current packages, same table shape
Migrating: 100%|██████████████████| 26/26 [00:42<00:00,  1.6s/tag]
Migrated ghcr.io/my-org/my-group/my-project/api:dev
Overwrote ghcr.io/my-org/my-group/my-project/api:1cd1a033
...
26 tag(s) migrated successfully.
```

A tag counts as "overwritten" if it already existed in GHCR before this run; migration
always proceeds either way — re-running is safe even if nothing changed upstream, since
`skopeo` no-ops on an unchanged push rather than failing. Any tag that fails to migrate or
can't be confirmed afterward is listed in a failures table at the end, and the process
exits non-zero if anything failed — the rest of the batch still runs to completion.

Or from your own code — `list_repositories` takes its config as arguments and returns
`models.Repository` objects:

```python
from gitlab import list_repositories

repositories = list_repositories(
    gitlab_url="https://gitlab.com",
    token="glpat-xxxxxxxxxxxx",
    project="my-group/my-project",
)
for repository in repositories:
    print(repository.path, repository.tag_names)
```

To add a dependency:

```bash
uv add <package>
```

## Project layout

```
.
├── src/
│   ├── gitlab2ghcr.py   # entry point: migrates every repo/tag and verifies it
│   ├── gitlab.py        # GitLab registry API client
│   ├── github.py        # GHCR/GitHub Packages API client
│   ├── migrate.py       # shells out to skopeo; verifies each copy
│   ├── utils.py         # env config + table output
│   ├── models.py        # pydantic models for registry responses
│   └── exceptions.py    # user-facing error types
├── .env.example         # env var template (committed)
├── .env                 # your real values (git-ignored)
├── pyproject.toml
└── uv.lock
```
