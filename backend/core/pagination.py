from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """{"count", "next", "previous", "results"}; ?page= and ?page_size= (max 100)."""

    page_size = 24
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_next_link(self):
        return _relative(super().get_next_link())

    def get_previous_link(self):
        return _relative(super().get_previous_link())


def _relative(url):
    """Paths instead of absolute URLs, so links stay correct behind a proxy."""
    if not url:
        return url
    from urllib.parse import urlsplit

    parts = urlsplit(url)
    return parts.path + ("?" + parts.query if parts.query else "")
