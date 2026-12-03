from dataclasses import dataclass


@dataclass
class S3Status:
    """Non-secret readiness state for future Amazon S3 document storage."""

    configured: bool
    connected: bool
    bucket_name: str
    region: str
    detail: str


class S3StorageService:
    """Prepared boundary for storing research artifacts and uploaded PDFs in Amazon S3."""

    def get_status(self, bucket_name: str, region: str) -> S3Status:
        if not bucket_name:
            return S3Status(
                configured=False,
                connected=False,
                bucket_name="",
                region=region,
                detail="AWS_S3_BUCKET not set. Using local SQLite storage.",
            )
        return S3Status(
            configured=True,
            connected=False,
            bucket_name=bucket_name,
            region=region,
            detail=f"Bucket '{bucket_name}' configured for future S3 integration (not connected).",
        )


s3_storage_service = S3StorageService()
