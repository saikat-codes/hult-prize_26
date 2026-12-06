from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


SENSITIVE_POST_PATHS = (
    '/login',
    '/signup',
    '/request-password-reset',
    '/create-team',
    '/join-team',
    '/admin/login/',
)


class RateLimitMiddleware:
    """Simple fixed-window per-IP rate limiter backed by Django's cache."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.window = getattr(settings, 'RATE_LIMIT_WINDOW', 60)
        self.general_limit = getattr(settings, 'RATE_LIMIT_GENERAL', 60)
        self.sensitive_limit = getattr(settings, 'RATE_LIMIT_SENSITIVE_POST', 10)
        self.static_prefix = getattr(settings, 'STATIC_URL', '/static/')
        self.media_prefix = getattr(settings, 'MEDIA_URL', '/media/')

    def __call__(self, request):
        path = request.path

        if (
            path == '/healthz'
            or path.startswith(self.static_prefix)
            or path.startswith(self.media_prefix)
        ):
            return self.get_response(request)

        ip = self._get_client_ip(request)
        is_sensitive_post = request.method == 'POST' and any(
            path.startswith(p) for p in SENSITIVE_POST_PATHS
        )

        if is_sensitive_post:
            key = f'rl:post:{ip}:{path}'
            limit = self.sensitive_limit
        else:
            key = f'rl:gen:{ip}'
            limit = self.general_limit

        if self._is_rate_limited(key, limit):
            response = HttpResponse(
                'Too many requests. Please slow down and try again in a minute.',
                status=429,
                content_type='text/plain',
            )
            response['Retry-After'] = str(self.window)
            return response

        return self.get_response(request)

    def _get_client_ip(self, request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')

    def _is_rate_limited(self, key, limit):
        added = cache.add(key, 1, timeout=self.window)
        if added:
            return False
        try:
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, timeout=self.window)
            return False
        return count > limit
