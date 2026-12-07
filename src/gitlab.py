from urllib.parse import quote
from exceptions import ProjectNotFound
from models import Repository
from utils import fetch


def list_repositories(gitlab_url: str, token: str, project: str) -> list[Repository]:
    """List a GitLab project's container repositories, tags included."""
    base = gitlab_url.rstrip("/")
    path = quote(project, safe="")
    url = f"{base}/api/v4/projects/{path}/registry/repositories"
    headers = {"PRIVATE-TOKEN": token}
    params: dict[str, str | int | None] = {"tags": "true", "per_page": 100, "page": 1}

    repositories = []
    while params["page"]:
        response = fetch(
            url,
            headers=headers,
            params=params,
            registry="GitLab",
            env_hint="GITLAB_URL",
            not_found=ProjectNotFound(project),
        )
        repositories.extend(Repository.model_validate(item) for item in response.json())
        params["page"] = response.headers.get("x-next-page")
    return repositories
