
from typing import Any

from cloudforge.models.schemas import DeploymentPlanRequest


def create_deployment_plan(
    request: DeploymentPlanRequest,
) -> dict[str, Any]:
    """Generate a deployment plan from validated settings."""

    warnings = []

    if request.memory_mb < 128:
        warnings.append(
            "Memory allocation is very low and may not suit production workloads."
        )

    if request.cpu_millicores < 250:
        warnings.append(
            "CPU allocation is below the recommended 250 millicores."
        )

    return {
        "valid": True,
        "service": request.service_name,
        "framework": request.framework,
        "deployment": {
            "port": request.port,
            "host": "0.0.0.0",
            "start_command": request.start_command,
        },
        "infrastructure": {
            "platform": "AWS ECS Fargate",
            "cpu_units": 256,
            "memory_mb": 512,
            "desired_count": 1,
        },
        "resources": {
            "cpu_millicores": request.cpu_millicores,
            "memory_mb": request.memory_mb,
        },
        "environment_variables": request.environment_variables,
        "security": {
            "secrets_included": False,
            "environment_variable_values_required": False,
            "source_execution_performed": False,
        },
        "warnings": warnings,
        "status": "deployment_plan_generated",
        "note": (
            "This is a deployment configuration plan only. "
            "No cloud resources were created."
        ),
    }
