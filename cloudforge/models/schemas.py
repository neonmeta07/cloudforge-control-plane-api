import re
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)
from cloudforge.config import MAX_SOURCE_LENGTH

class CodeAnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(
        min_length=1,
        max_length=MAX_SOURCE_LENGTH,
        description="Source code to analyze without executing it.",
    )

    @field_validator("source")
    @classmethod
    def validate_source(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Source code cannot be empty or whitespace.")
        return value


class PayloadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payload: dict[str, Any] = Field(
        description="JSON object to validate and process."
    )


class DeploymentPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_name: str = Field(min_length=1, max_length=100)
    framework: Literal["FastAPI", "Express"]
    port: int = Field(default=8000, ge=1024, le=65535)
    start_command: str = Field(min_length=1, max_length=500)
    cpu_millicores: int = Field(default=250, ge=100, le=4000)
    memory_mb: int = Field(default=512, ge=64, le=8192)
    environment_variables: list[str] = Field(
        default_factory=list,
        max_length=50,
    )

    @field_validator("service_name", "framework", "start_command")
    @classmethod
    def validate_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be empty or whitespace.")
        return value.strip()

    @field_validator("service_name")
    @classmethod
    def validate_service_name(cls, value: str) -> str:
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", value):
            raise ValueError(
                "Service name may contain only letters, numbers, "
                "hyphens, and underscores."
            )
        return value

    @field_validator("environment_variables")
    @classmethod
    def validate_environment_variables(
        cls, values: list[str]
    ) -> list[str]:
        for name in values:
            if not re.fullmatch(r"[A-Z_][A-Z0-9_]*", name):
                raise ValueError(
                    f"Invalid environment variable name: {name}"
                )

        if len(values) != len(set(values)):
            raise ValueError(
                "Duplicate environment variable names are not allowed."
            )

        return values
