"""GitLab Container Registry helpers."""

import os
from urllib.parse import quote

from dotenv import load_dotenv
from requests import RequestException, get

from exceptions import (
    AuthenticationError,
    MissingConfig,
    ProjectNotFound,
    RegistryAPIError,
)
from models import Repository

load_dotenv()


def env(name):
    value = os.environ.get(name)
    if not value:
        raise MissingConfig(name)
    return value


def list_repositories(gitlab_url, token, project):
    """List a GitLab project's container repositories, tags included."""
    base = gitlab_url.rstrip("/")
    path = quote(project, safe="")
    url = f"{base}/api/v4/projects/{path}/registry/repositories"
    headers = {"PRIVATE-TOKEN": token}
    params = {"tags": "true", "per_page": 100, "page": 1}

    repositories = []
    while params["page"]:
        response = fetch(url, headers=headers, params=params, project=project)
        repositories.extend(Repository.model_validate(item) for item in response.json())
        params["page"] = response.headers.get("x-next-page")
    return repositories


def fetch(url, headers, params, project):
    """GET `url`, turning transport and HTTP errors into friendly exceptions."""
    try:
        response = get(url, headers=headers, params=params, timeout=30)
    except RequestException as error:
        raise RegistryAPIError(
            f"Could not reach {url} ({type(error).__name__}). Check GITLAB_URL and your network."
        ) from error

    if response.status_code in (401, 403):
        raise AuthenticationError()
    if response.status_code == 404:
        raise ProjectNotFound(project)
    if not response.ok:
        raise RegistryAPIError(
            f"GitLab returned {response.status_code} {response.reason} for {url}"
        )
    return response


def print_repositories(repositories):
    """Print repositories as a table, showing at most three tags each."""
    if not repositories:
        print("No container repositories found.")
        return

    rows = []
    for repository in repositories:
        tags = repository.tag_names
        shown = ", ".join(tags[:3])
        if len(tags) > 3:
            shown += f", +{len(tags) - 3} more"
        rows.append([str(repository.id), repository.path, str(len(tags)), shown or "-"])

    print_table(["ID", "REPOSITORY", "TAGS", "TAG NAMES"], rows)
    print(f"\n{len(rows)} repositories")


def print_table(headers, rows):
    """Print rows of strings padded to equal column widths."""
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]

    def line(cells):
        return "  ".join(c.ljust(w) for c, w in zip(cells, widths)).rstrip()

    print(line(headers))
    print(line(["-" * w for w in widths]))
    for row in rows:
        print(line(row))
