import sys

from exceptions import Gitlab2GhcrError
from gitlab import list_repositories
from utils import env, print_repositories


def main():
    repositories = list_repositories(
        gitlab_url=env("GITLAB_URL"),
        token=env("GITLAB_TOKEN"),
        project=env("GITLAB_PROJECT"),
    )
    print_repositories(repositories)


if __name__ == "__main__":
    try:
        main()
    except Gitlab2GhcrError as error:
        sys.exit(f"Error: {error}")
