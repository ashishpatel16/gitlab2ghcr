from urllib.parse import quote

from requests import RequestException, get

from exceptions import AuthenticationError, ProjectNotFound, RegistryAPIError
from models import Repository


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
