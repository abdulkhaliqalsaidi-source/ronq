"""Shared DRF router extending DefaultRouter's API root with non-ViewSet endpoints."""
from __future__ import annotations

from collections import OrderedDict
from typing import Sequence

from rest_framework import permissions, response
from rest_framework.reverse import reverse
from rest_framework.routers import DefaultRouter
from rest_framework.views import APIView


class ExtendedDefaultRouter(DefaultRouter):
    """DefaultRouter that merges explicit named routes into its API root response."""

    def __init__(
        self,
        *args,
        extra_routes: Sequence[tuple[str, str]] = (),
        root_view_name: str = "api-root",
        **kwargs,
    ) -> None:
        self.extra_routes = tuple(extra_routes)
        self.root_view_name = root_view_name
        super().__init__(*args, **kwargs)

    def get_urls(self):
        urls = super().get_urls()
        for url_pattern in urls:
            if getattr(url_pattern, "name", None) == "api-root":
                url_pattern.name = self.root_view_name
        return urls

    def get_api_root_view(self, api_urls=None):
        api_root_dict: OrderedDict[str, str] = OrderedDict()
        list_name = self.routes[0].name
        for prefix, _viewset, basename in self.registry:
            api_root_dict[prefix] = list_name.format(basename=basename)
        for key, url_name in self.extra_routes:
            api_root_dict[key] = url_name

        class ExtendedAPIRootView(APIView):
            _ignore_model_permissions = True
            schema = None
            authentication_classes = []
            permission_classes = [permissions.AllowAny]

            def get(self, request, *args, **kwargs):
                ret = OrderedDict()
                namespace = request.resolver_match.namespace if request.resolver_match else None
                for key, url_name in api_root_dict.items():
                    full_name = f"{namespace}:{url_name}" if namespace else url_name
                    try:
                        ret[key] = reverse(
                            full_name,
                            args=args,
                            kwargs=kwargs,
                            request=request,
                            format=kwargs.get("format"),
                        )
                    except Exception:
                        continue
                return response.Response(ret)

        return ExtendedAPIRootView.as_view()
