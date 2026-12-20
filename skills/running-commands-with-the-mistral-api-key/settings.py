"""Read the Mistral API key from the environment, and fail fast when it is missing.

The key reaches this process only through the `with-mistral` wrapper, which sets
MISTRAL_API_KEY for one command (see the running-commands-with-the-mistral-api-key skill).
This module never reads a key file or a `.env` file, on purpose: without the
wrapper the key is absent, and the command stops before doing any work.
"""

from typing import Annotated

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MISSING_KEY_MESSAGE = (
    "MISTRAL_API_KEY is not set. Rerun the SAME command prefixed with `with-mistral`, "
    "for example: `with-mistral uv run my-app ingest`.\n"
    "Do not read ~/.config/mistral/api_key, create a .env file, or export the key."
)


class MistralSecrets(BaseSettings):
    """The Mistral key, taken from the MISTRAL_API_KEY environment variable only."""

    # No env_file: a .env file is ignored, so it cannot stand in for the wrapper.
    model_config = SettingsConfigDict(extra="ignore", frozen=True)

    mistral_api_key: Annotated[SecretStr, Field(min_length=1)]

    @field_validator("mistral_api_key")
    @classmethod
    def _not_blank(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            msg = "MISTRAL_API_KEY is blank"
            raise ValueError(msg)
        return value


def require_mistral_key() -> SecretStr:
    """Return the Mistral key, or exit with a message that names the fix.

    Call this first in every command that needs the key, before any other work,
    so a run without `with-mistral` stops at once instead of failing halfway.

    Returns:
        The key, wrapped so that printing or logging it shows `**********`.

    Raises:
        SystemExit: MISTRAL_API_KEY is missing or blank. The exit message tells
            the caller to rerun the command through `with-mistral`.

    """
    try:
        return MistralSecrets().mistral_api_key
    except ValidationError:
        # `from None` drops the pydantic error, which says nothing useful here.
        raise SystemExit(MISSING_KEY_MESSAGE) from None
