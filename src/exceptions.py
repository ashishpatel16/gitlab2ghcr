class Gitlab2GhcrError(Exception):
    """Base class for expected failures, printed without a traceback."""


class MissingConfig(Gitlab2GhcrError):
    def __init__(self, name):
        super().__init__(f"{name} is not set. Add it to .env (see .env.example) or export it.")


class AuthenticationError(Gitlab2GhcrError):
    def __init__(self, registry="GitLab"):
        super().__init__(f"{registry} rejected the token. Check that it is valid and not expired.")


class ProjectNotFound(Gitlab2GhcrError):
    def __init__(self, project):
        super().__init__(f"Project '{project}' not found, or the token cannot read its registry.")


class OwnerNotFound(Gitlab2GhcrError):
    def __init__(self, owner):
        super().__init__(
            f"Owner '{owner}' not found on GitHub, or the token cannot read its packages."
        )


class RegistryAPIError(Gitlab2GhcrError):
    """An unexpected response from a registry API."""


class ImageCopyError(Gitlab2GhcrError):
    """Copying an image between registries failed."""


class MigrationVerificationFailed(Gitlab2GhcrError):
    def __init__(self, dest_ref):
        super().__init__(f"Could not confirm {dest_ref} migrated correctly — check GHCR manually.")
