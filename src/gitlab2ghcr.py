import sys
from exceptions import Gitlab2GhcrError
from gitlab import list_repositories
from github import list_images
from utils import env, print_images, print_repositories


def main():
    repositories = list_repositories(
        gitlab_url=env("GITLAB_URL"),
        token=env("GITLAB_TOKEN"),
        project=env("GITLAB_PROJECT"),
    )
    print_repositories(repositories)

    images = list_images(
        owner=env("GITHUB_OWNER"),
        token=env("GITHUB_TOKEN"),
    )
    print_images(images)


if __name__ == "__main__":
    try:
        main()
    except Gitlab2GhcrError as error:
        sys.exit(f"Error: {error}")
