import os
from dotenv import load_dotenv
from requests import RequestException, Response, get
from exceptions import AuthenticationError, Gitlab2GhcrError, MissingConfig, RegistryAPIError
from models import Package, Repository

load_dotenv()


def env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise MissingConfig(name)
    return value


def fetch(
    url: str,
    headers: dict[str, str],
    params: dict[str, str | int | None],
    registry: str,
    env_hint: str,
    not_found: Gitlab2GhcrError,
) -> Response:
    """GET `url`, turning transport and HTTP errors into friendly exceptions."""
    try:
        response = get(url, headers=headers, params=params, timeout=30)
    except RequestException as error:
        raise RegistryAPIError(
            f"Could not reach {url} ({type(error).__name__}). Check {env_hint} and your network."
        ) from error

    if response.status_code in (401, 403):
        raise AuthenticationError(registry)
    if response.status_code == 404:
        raise not_found
    if not response.ok:
        raise RegistryAPIError(
            f"{registry} returned {response.status_code} {response.reason} for {url}"
        )
    return response


def print_repositories(repositories: list[Repository]) -> None:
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


def print_images(images: list[Package]) -> None:
    """Print GHCR packages as a table, showing at most three tags each."""
    if not images:
        print("No container packages found.")
        return

    rows = []
    for image in images:
        tags = image.tags
        shown = ", ".join(tags[:3])
        if len(tags) > 3:
            shown += f", +{len(tags) - 3} more"
        rows.append([str(image.id), image.name, str(len(tags)), shown or "-"])

    print_table(["ID", "PACKAGE", "TAGS", "TAG NAMES"], rows)
    print(f"\n{len(rows)} packages")


def print_summary(succeeded: int, failed: list[tuple[str, str, str]]) -> None:
    """Print a final migration count, plus a table of any failures."""
    print(f"\n{succeeded} tag(s) migrated successfully.")
    if not failed:
        return

    print(f"{len(failed)} tag(s) failed:\n")
    print_table(["REPOSITORY", "TAG", "REASON"], [list(row) for row in failed])


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Print rows of strings padded to equal column widths."""
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]

    def line(cells: list[str]) -> str:
        return "  ".join(c.ljust(w) for c, w in zip(cells, widths)).rstrip()

    print(line(headers))
    print(line(["-" * w for w in widths]))
    for row in rows:
        print(line(row))
