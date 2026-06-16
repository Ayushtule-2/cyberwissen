from typing import Any
from typing import Any, Optional


def success_response(
    message: str,
    data: Any = None,
    correlation_id: Optional[str] = None,
):
    return {
        "success": True,
        "message": message,
        "data": data,
        "errors": None,
        "correlationId": correlation_id,
    }


def error_response(
    message: str,
    errors: Any = None,
    correlation_id: Optional[str] = None,
):
    return {
        "success": False,
        "message": message,
        "data": None,
        "errors": errors,
        "correlationId": correlation_id,
    }
