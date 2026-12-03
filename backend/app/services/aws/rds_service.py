from dataclasses import dataclass


@dataclass
class RDSStatus:
    """Non-secret readiness state for future Amazon RDS persistence."""

    configured: bool
    connected: bool
    host: str
    region: str
    detail: str


class RDSConfigService:
    """Prepared boundary for migrating ResearchRepository from SQLite to Amazon RDS (PostgreSQL)."""

    def get_status(self, rds_host: str, region: str) -> RDSStatus:
        if not rds_host:
            return RDSStatus(
                configured=False,
                connected=False,
                host="",
                region=region,
                detail="AWS_RDS_HOST not set. Using persistent local SQLite database.",
            )
        return RDSStatus(
            configured=True,
            connected=False,
            host=rds_host,
            region=region,
            detail=f"RDS host '{rds_host}' configured for future migration (using SQLite locally).",
        )


rds_config_service = RDSConfigService()
