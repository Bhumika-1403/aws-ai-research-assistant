import os
from dataclasses import dataclass


@dataclass
class IAMStatus:
    """Represents local AWS credential discovery without exposing any secrets."""

    configured: bool
    verified: bool
    auth_method: str
    detail: str


class IAMConfigService:
    """Checks whether standard AWS credential indicators exist without creating resources."""

    def inspect_local_credentials(self) -> IAMStatus:
        """
        Inspect environment-level AWS configuration indicators safely.

        Never returns or logs credential values. Does not claim verified AWS connectivity
        unless an actual STS GetCallerIdentity check is explicitly performed and succeeds.
        """
        has_env_creds = bool(
            os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY")
        )
        has_profile = bool(os.environ.get("AWS_PROFILE") or os.environ.get("AWS_WEB_IDENTITY_TOKEN_FILE"))

        if has_env_creds or has_profile:
            method = "aws_profile" if has_profile else "environment_variables"
            return IAMStatus(
                configured=True,
                verified=False,
                auth_method=method,
                detail="Local AWS credential indicators detected, but live STS verification is disabled in Mock Mode.",
            )

        return IAMStatus(
            configured=False,
            verified=False,
            auth_method="none",
            detail="No AWS credentials configured. Running safely in local Mock Mode.",
        )


iam_config_service = IAMConfigService()
