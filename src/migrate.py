from subprocess import CalledProcessError, run
from exceptions import ImageCopyError, MigrationVerificationFailed
from models import Version


def migrate_image(source_ref: str, dest_ref: str, source_creds: str, dest_creds: str) -> None:
    """Copy one image, every platform variant included, from source_ref to dest_ref via skopeo."""
    try:
        run(
            [
                "skopeo",
                "copy",
                "--all",
                f"docker://{source_ref}",
                f"docker://{dest_ref}",
                "--src-creds",
                source_creds,
                "--dest-creds",
                dest_creds,
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise ImageCopyError(
            "skopeo not found on PATH. Install it (see README) and retry."
        ) from error
    except CalledProcessError as error:
        raise ImageCopyError(
            f"skopeo copy failed for {source_ref} -> {dest_ref}: {error.stderr.strip()}"
        ) from error


def confirm_migration(versions: list[Version], tag: str, dest_ref: str) -> None:
    """Verify `tag` resolves to a real version in GHCR after the copy."""
    if not any(tag in version.tags for version in versions):
        raise MigrationVerificationFailed(dest_ref)
