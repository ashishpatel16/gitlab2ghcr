import sys
from exceptions import Gitlab2GhcrError
from gitlab import list_repositories
from github import auth_headers, list_images, list_versions, resolve_base, whoami
from migrate import confirm_migration, migrate_image
from tqdm import tqdm
from utils import env, print_images, print_repositories, print_summary


def main():
    gitlab_url = env("GITLAB_URL")
    gitlab_token = env("GITLAB_TOKEN")
    gitlab_project = env("GITLAB_PROJECT")
    github_registry = env("GITHUB_REGISTRY")
    github_owner = env("GITHUB_OWNER")
    github_token = env("GITHUB_TOKEN")

    repositories = list_repositories(gitlab_url, gitlab_token, gitlab_project)
    print_repositories(repositories)

    before_images = list_images(github_owner, github_token)
    print_images(before_images)
    before_tags = {image.name: set(image.tags) for image in before_images}

    headers = auth_headers(github_token)
    base = resolve_base(github_owner, headers)
    source_creds = f"anything:{gitlab_token}"
    dest_creds = f"{whoami(github_token)}:{github_token}"

    tasks = [(repository, tag) for repository in repositories for tag in repository.tag_names]

    succeeded = 0
    failed = []
    progress = tqdm(tasks, desc="Migrating", unit="tag")
    for repository, tag in progress:
        name = repository.path.lower()
        source_ref = f"{repository.location}:{tag}"
        dest_ref = f"{github_registry}/{github_owner}/{repository.path}:{tag}".lower()
        existed_before = tag in before_tags.get(name, set())
        progress.set_description(f"{name}:{tag}")

        try:
            migrate_image(source_ref, dest_ref, source_creds, dest_creds)
            versions = list_versions(base, name, headers, github_owner)
            confirm_migration(versions, tag, dest_ref)
        except Gitlab2GhcrError as error:
            failed.append((repository.path, tag, str(error)))
            tqdm.write(f"FAILED {dest_ref}: {error}")
            continue

        succeeded += 1
        tqdm.write(f"{'Overwrote' if existed_before else 'Migrated'} {dest_ref}")

    print_summary(succeeded, failed)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Gitlab2GhcrError as error:
        sys.exit(f"Error: {error}")
