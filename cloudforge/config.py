import os


def get_port() -> int:
    """Read the deployment port, falling back safely to 8000."""
    try:
        port = int(os.getenv("PORT", "8000"))
        return port if 1024 <= port <= 65535 else 8000
    except ValueError:
        return 8000


PORT = get_port()

SERVICE_NAME = "CloudForge Control Plane API"
VERSION = "1.0.0"

# Resource limits protect the API from excessively large requests.
MAX_SOURCE_LENGTH = 200_000
MAX_PAYLOAD_BYTES = 1_000_000
MAX_COMPUTE_N = 100_000
