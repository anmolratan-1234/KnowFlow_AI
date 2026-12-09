import logging
import uuid
from rest_framework.response import Response
from rest_framework.views import exception_handler

log = logging.getLogger(__name__)

def api_exception_handler(exc, context):
    """PRD error envelope; never leaks stack traces."""
    request_id = str(uuid.uuid4())
    resp = exception_handler(exc, context)
    if resp is None:
        log.exception("unhandled error request_id=%s", request_id)
        return Response({"error": {"code": "INTERNAL_ERROR", "message": "Something went wrong.",
                                   "request_id": request_id, "details": {}}}, status=500)
    resp.data = {"error": {"code": str(getattr(exc, "default_code", "error")).upper(),
                           "message": "Request failed.", "request_id": request_id, "details": resp.data}}
    return resp


from rest_framework.exceptions import APIException  # noqa: E402

class Conflict(APIException):
    status_code = 409
    default_detail = "The request conflicts with the current state."
    default_code = "conflict"

class Unauthorized(APIException):
    status_code = 401
    default_detail = "Authentication failed."
    default_code = "unauthorized"
