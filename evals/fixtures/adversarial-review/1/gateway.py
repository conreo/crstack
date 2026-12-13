"""Minimal request gateway."""

ROUTES = {}


def route(path):
    def register(handler):
        ROUTES[path] = handler
        return handler
    return register


@route("/health")
def health(request):
    return 200, "ok"


def handle(request):
    handler = ROUTES.get(request["path"])
    if handler is None:
        return 404, "not found"
    return handler(request)
