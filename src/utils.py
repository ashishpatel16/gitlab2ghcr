import os

from dotenv import load_dotenv

from exceptions import MissingConfig

load_dotenv()


def env(name):
    value = os.environ.get(name)
    if not value:
        raise MissingConfig(name)
    return value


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
