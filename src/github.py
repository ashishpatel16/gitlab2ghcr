from urllib.parse import quote
from exceptions import OwnerNotFound, RegistryAPIError
from models import Package, Version
from utils import fetch

API = "https://api.github.com"


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}


def whoami(token: str) -> str:
    """Return the GitHub login that owns `token` — the identity skopeo must authenticate as."""
    response = fetch(
        f"{API}/user",
        auth_headers(token),
        {},
        registry="GitHub",
        env_hint="GITHUB_REGISTRY",
        not_found=RegistryAPIError("GitHub user lookup returned 404, which should not happen."),
    )
    return response.json()["login"]


def resolve_base(owner: str, headers: dict[str, str]) -> str:
    """Return the GHCR packages base URL for owner. Orgs and users use different URLs."""
    base = f"{API}/orgs/{quote(owner, safe='')}"
    try:
        fetch(
            f"{base}/packages",
            headers,
            {"package_type": "container", "per_page": 1, "page": 1},
            registry="GitHub",
            env_hint="GITHUB_REGISTRY",
            not_found=OwnerNotFound(owner),
        )
        return base
    except OwnerNotFound:
        return f"{API}/users/{quote(owner, safe='')}"


def list_images(owner: str, token: str) -> list[Package]:
    """List GHCR container packages for a GitHub org or user, tags included."""
    headers = auth_headers(token)
    base, packages = list_packages(owner, headers)

    images = []
    for package in packages:
        versions = list_versions(base, package.name, headers, owner)
        tags = [tag for version in versions for tag in version.tags]
        images.append(package.model_copy(update={"tags": tags}))
    return images


def list_packages(owner: str, headers: dict[str, str]) -> tuple[str, list[Package]]:
    """Return (base_url, packages) for owner."""
    base = resolve_base(owner, headers)
    params: dict[str, str | int] = {"package_type": "container", "per_page": 100, "page": 1}

    packages: list[Package] = []
    while True:
        response = fetch(
            f"{base}/packages",
            headers,
            params,
            registry="GitHub",
            env_hint="GITHUB_REGISTRY",
            not_found=OwnerNotFound(owner),
        )
        items = response.json()
        packages.extend(Package.model_validate(item) for item in items)
        if len(items) < params["per_page"]:
            break
        params["page"] += 1
    return base, packages


def list_versions(
    base: str, package_name: str, headers: dict[str, str], owner: str
) -> list[Version]:
    """List every version (one per pushed manifest) of one container package, tags included."""
    path = quote(package_name, safe="")
    params: dict[str, int] = {"per_page": 100, "page": 1}

    versions: list[Version] = []
    while True:
        response = fetch(
            f"{base}/packages/container/{path}/versions",
            headers,
            params,
            registry="GitHub",
            env_hint="GITHUB_REGISTRY",
            not_found=OwnerNotFound(owner),
        )
        items = response.json()
        for item in items:
            tags = item.get("metadata", {}).get("container", {}).get("tags", [])
            versions.append(Version.model_validate({**item, "tags": tags}))
        if len(items) < params["per_page"]:
            break
        params["page"] += 1
    return versions
