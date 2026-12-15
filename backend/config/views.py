from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_safe


@require_safe
def healthz(request: HttpRequest) -> JsonResponse:
    """
    Liveness: the process is up. Must not touch the database or other
    services.
    """

    return JsonResponse({"status": "ok"})
