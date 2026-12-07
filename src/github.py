from urllib.parse import quote
from exceptions import OwnerNotFound
from models import Package
from utils import fetch

API = "https://api.github.com"


def list_images(owner: str, token: str) -> list[Package]:
    """List GHCR container packages for a GitHub org or user, tags included."""
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    base, packages = list_packages(owner, headers)

    images = []
    for package in packages:
        tags = list_tags(base, package.name, headers, owner)
        images.append(package.model_copy(update={"tags": tags}))
    return images


def list_packages(owner: str, headers: dict[str, str]) -> tuple[str, list[Package]]:
    """Return (base_url, packages) for owner. Orgs and users use different URLs."""
    base = f"{API}/orgs/{quote(owner, safe='')}"
    params: dict[str, str | int] = {"package_type": "container", "per_page": 100, "page": 1}
    try:
        response = fetch(
            f"{base}/packages",
            headers,
            params,
            registry="GitHub",
            env_hint="GITHUB_REGISTRY",
            not_found=OwnerNotFound(owner),
        )
    except OwnerNotFound:
        base = f"{API}/users/{quote(owner, safe='')}"
        response = fetch(
            f"{base}/packages",
            headers,
            params,
            registry="GitHub",
            env_hint="GITHUB_REGISTRY",
            not_found=OwnerNotFound(owner),
        )

    items = response.json()
    packages = [Package.model_validate(item) for item in items]
    while len(items) == params["per_page"]:
        params["page"] += 1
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
    return base, packages


def list_tags(base: str, package_name: str, headers: dict[str, str], owner: str) -> list[str]:
    """Flatten every version's tags for one container package."""
    path = quote(package_name, safe="")
    params: dict[str, int] = {"per_page": 100, "page": 1}

    tags: list[str] = []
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
        for version in items:
            tags.extend(version.get("metadata", {}).get("container", {}).get("tags", []))
        if len(items) < params["per_page"]:
            break
        params["page"] += 1
    return tags
