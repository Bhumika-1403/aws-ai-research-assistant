from dataclasses import dataclass

from app.services.aws.iam_service import iam_config_service


@dataclass
class BedrockConnectionStatus:
    """Non-secret status snapshot for Amazon Bedrock readiness."""

    connected: bool
    label: str
    region: str
    model_id: str
    detail: str


class BedrockService:
    """
    Prepared integration boundary for Amazon Bedrock (`boto3` bedrock-runtime).

    Currently preserves Mock Mode by default and never creates AWS resources or
    reports AWS as connected without verified credentials and connectivity.
    """

    def check_status(self, region: str, model_id: str, ai_mode: str) -> BedrockConnectionStatus:
        iam_status = iam_config_service.inspect_local_credentials()
        if ai_mode == "mock":
            return BedrockConnectionStatus(
                connected=False,
                label="Mock Mode",
                region=region,
                model_id=model_id,
                detail="Using local Mock AI synthesis. Target region is saved for future Bedrock activation.",
            )

        if not iam_status.configured:
            return BedrockConnectionStatus(
                connected=False,
                label="AWS Bedrock Not Configured",
                region=region,
                model_id=model_id,
                detail=iam_status.detail,
            )

        return BedrockConnectionStatus(
            connected=False,
            label="AWS Bedrock Not Configured",
            region=region,
            model_id=model_id,
            detail="Live Bedrock network invocation is disabled until explicitly enabled with verified IAM access.",
        )

    def build_converse_request(self, prompt: str, region: str, model_id: str) -> dict[str, object]:
        """Prepare the standard Amazon Bedrock Converse API payload for the next AWS phase."""
        return {
            "region_name": region,
            "modelId": model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ],
            "inferenceConfig": {
                "maxTokens": 1500,
                "temperature": 0.3,
            },
        }

    def invoke_research_synthesis(self, prompt: str, region: str, model_id: str) -> str:
        """
        Placeholder entry point for future `boto3.client('bedrock-runtime', region_name=region).converse(...)`.
        """
        _prepared_payload = self.build_converse_request(prompt, region, model_id)
        raise RuntimeError(
            f"Amazon Bedrock live invocation for model '{model_id}' in region '{region}' is not active. "
            "Switch AI Mode to 'mock' or configure verified AWS credentials."
        )


bedrock_service = BedrockService()
