from contextvars import ContextVar

_request_ip = ContextVar("request_ip", default=None)


def get_request_ip():
    """IP of the request being handled, or None outside a request."""
    return _request_ip.get()


class RequestIPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        token = _request_ip.set(request.META.get("REMOTE_ADDR") or None)
        try:
            return self.get_response(request)
        finally:
            _request_ip.reset(token)
