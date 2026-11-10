"""HTTP client and resource retrieval for Flagsmith Management API.

Guarantees:
- Read-only: Only GET operations are implemented.
- Strict authentication via 'Authorization: Api-Key <MASTER_API_KEY>'.
- Credentials are never logged, stored in error strings, or returned in models.
- Full pagination with loop detection and origin validation.
- SSRF and redirect protection.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional, Set
from urllib.parse import urljoin, urlparse

import httpx

from app.integrations.flagsmith.config import FlagsmithIntegrationConfig
from app.integrations.flagsmith.exceptions import (
    FlagsmithAuthenticationError,
    FlagsmithConnectionError,
    FlagsmithInvalidResponseError,
    FlagsmithNotFoundError,
    FlagsmithPaginationError,
    FlagsmithPermissionError,
    FlagsmithRateLimitError,
    FlagsmithServerError,
    FlagsmithSSRFError,
    FlagsmithTimeoutError,
)
from app.integrations.flagsmith.ssrf import validate_url_target

logger = logging.getLogger("rampart.integrations.flagsmith")


class FlagsmithManagementClient:
    """Read-only HTTP client for Flagsmith Management API."""

    def __init__(
        self,
        config: FlagsmithIntegrationConfig,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self.config = config
        self.base_url = config.api_url.rstrip("/")

        # Validate initial base URL against SSRF policy
        validate_url_target(
            self.base_url,
            allow_private_ips=config.allow_private_ips,
            allow_insecure_http=config.allow_insecure_http,
        )

        headers = {
            "Authorization": f"Api-Key {config.get_raw_master_api_key()}",
            "Accept": "application/json",
            "User-Agent": "RAMPART-Flagsmith-Adapter/1.0",
        }

        timeout = httpx.Timeout(
            connect=config.connect_timeout,
            read=config.read_timeout,
            write=config.read_timeout,
            pool=config.connect_timeout,
        )

        self._client = http_client or httpx.Client(
            headers=headers,
            timeout=timeout,
            verify=config.verify_tls,
            follow_redirects=False,
        )
        self._owns_client = http_client is None

    def close(self) -> None:
        """Close the underlying HTTP client if owned."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> FlagsmithManagementClient:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def _resolve_url(self, path_or_url: str) -> str:
        """Resolve a relative or absolute path against the API base URL."""
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url

        path = "/" + path_or_url.lstrip("/")
        if path.startswith("/api/v1/"):
            path = path[len("/api/v1") :]

        return f"{self.base_url}{path}"

    def _send_request(
        self,
        url: str,
        params: Optional[dict[str, Any]] = None,
        max_redirects: int = 3,
    ) -> httpx.Response:
        """Execute safe HTTP request with SSRF and redirect validation."""
        current_url = url
        redirect_count = 0

        while True:
            # Validate URL before every network request
            validate_url_target(
                current_url,
                allow_private_ips=self.config.allow_private_ips,
                allow_insecure_http=self.config.allow_insecure_http,
            )

            try:
                response = self._client.get(current_url, params=params)
            except httpx.ConnectTimeout as exc:
                raise FlagsmithTimeoutError("Connection timeout contacting Flagsmith API") from exc
            except httpx.ReadTimeout as exc:
                raise FlagsmithTimeoutError("Read timeout waiting for Flagsmith API response") from exc
            except httpx.TimeoutException as exc:
                raise FlagsmithTimeoutError(f"Flagsmith API request timed out: {type(exc).__name__}") from exc
            except httpx.ConnectError as exc:
                raise FlagsmithConnectionError(f"Connection failed to Flagsmith API: {type(exc).__name__}") from exc
            except httpx.RequestError as exc:
                raise FlagsmithConnectionError(f"Network error contacting Flagsmith API: {type(exc).__name__}") from exc

            # Handle redirects securely
            if response.is_redirect:
                redirect_count += 1
                if redirect_count > max_redirects:
                    raise FlagsmithConnectionError("Too many redirects from Flagsmith API")

                location = response.headers.get("location")
                if not location:
                    raise FlagsmithInvalidResponseError("Redirect response missing Location header")

                target_url = urljoin(current_url, location)

                # Verify origin matches base URL to prevent credential leakage
                base_parsed = urlparse(self.base_url)
                target_parsed = urlparse(target_url)
                if (target_parsed.scheme, target_parsed.netloc) != (base_parsed.scheme, base_parsed.netloc):
                    raise FlagsmithSSRFError(
                        f"Redirect to untrusted origin '{target_parsed.netloc}' rejected to prevent credential exposure"
                    )

                # Query params are typically attached on initial request only
                params = None
                current_url = target_url
                continue

            break

        # Map HTTP status codes to typed exceptions
        status_code = response.status_code
        if status_code == 401:
            raise FlagsmithAuthenticationError(
                "Flagsmith Management API authentication failed: invalid or unauthorized Master API key"
            )
        elif status_code == 403:
            raise FlagsmithPermissionError(
                "Flagsmith Management API permission denied: insufficient privileges"
            )
        elif status_code == 404:
            raise FlagsmithNotFoundError("Flagsmith resource not found")
        elif status_code == 429:
            raise FlagsmithRateLimitError("Flagsmith Management API rate limit exceeded")
        elif status_code >= 500:
            raise FlagsmithServerError(
                f"Flagsmith server returned HTTP {status_code}",
                status_code=status_code,
            )
        elif status_code >= 400:
            raise FlagsmithInvalidResponseError(
                f"Flagsmith API request failed with client error HTTP {status_code}"
            )

        return response

    def get_raw(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        """Retrieve a single unpaginated resource and return parsed JSON."""
        resolved_url = self._resolve_url(path)
        response = self._send_request(resolved_url, params=params)
        try:
            return response.json()
        except Exception as exc:
            raise FlagsmithInvalidResponseError("Failed to parse Flagsmith API response as JSON") from exc

    def get_paginated(
        self,
        path: str,
        params: Optional[dict[str, Any]] = None,
    ) -> List[dict[str, Any]]:
        """Retrieve all pages of a paginated resource.

        Guarantees:
        - Detects and breaks pagination loops.
        - Validates next-page URLs against the configured API origin.
        - Respects maximum page limit.
        - Handles unpaginated lists transparently.
        """
        initial_url = self._resolve_url(path)
        base_parsed = urlparse(self.base_url)
        all_results: List[dict[str, Any]] = []
        visited_urls: Set[str] = set()
        page_count = 0

        current_url: Optional[str] = initial_url
        current_params = params

        while current_url:
            if current_url in visited_urls:
                raise FlagsmithPaginationError(
                    f"Pagination loop detected on URL: {current_url}"
                )
            visited_urls.add(current_url)

            # Validate next-page origin
            parsed_current = urlparse(current_url)
            if (parsed_current.scheme, parsed_current.netloc) != (base_parsed.scheme, base_parsed.netloc):
                raise FlagsmithPaginationError(
                    f"Next-page URL origin '{parsed_current.netloc}' does not match configured API origin '{base_parsed.netloc}'"
                )

            page_count += 1
            if page_count > self.config.max_pages:
                raise FlagsmithPaginationError(
                    f"Pagination exceeded maximum page limit of {self.config.max_pages}"
                )

            response = self._send_request(current_url, params=current_params)
            try:
                data = response.json()
            except Exception as exc:
                raise FlagsmithInvalidResponseError(
                    "Flagsmith paginated API response contains invalid JSON"
                ) from exc

            # If response is directly a list, it is unpaginated
            if isinstance(data, list):
                if len(all_results) + len(data) > self.config.max_total_results:
                    raise FlagsmithPaginationError(
                        f"Response item count exceeds maximum total limit of {self.config.max_total_results}"
                    )
                all_results.extend(data)
                break

            # Standard Django REST Framework PageNumberPagination
            if isinstance(data, dict):
                results = data.get("results")
                if results is None:
                    # Some endpoints return dict directly
                    all_results.append(data)
                    break
                elif isinstance(results, list):
                    if len(all_results) + len(results) > self.config.max_total_results:
                        raise FlagsmithPaginationError(
                            f"Pagination exceeded maximum total result limit of {self.config.max_total_results}"
                        )
                    all_results.extend(results)
                    next_url = data.get("next")
                    if next_url:
                        current_url = next_url
                        current_params = None  # Next URL already includes page query params
                    else:
                        current_url = None
                else:
                    raise FlagsmithInvalidResponseError(
                        "Flagsmith API 'results' field is not a list"
                    )
            else:
                raise FlagsmithInvalidResponseError(
                    f"Unexpected Flagsmith API response structure: {type(data).__name__}"
                )

        return all_results

    def get_projects(self) -> List[dict[str, Any]]:
        """GET /api/v1/projects/"""
        return self.get_paginated("/projects/")

    def get_project(self, project_id: int) -> dict[str, Any]:
        """GET /api/v1/projects/{project_id}/"""
        return self.get_raw(f"/projects/{project_id}/")

    def get_project_environments(self, project_id: int) -> List[dict[str, Any]]:
        """GET /api/v1/projects/{project_id}/environments/"""
        return self.get_paginated(f"/projects/{project_id}/environments/")

    def get_environment(self, environment_api_key: str) -> dict[str, Any]:
        """GET /api/v1/environments/{environment_api_key}/"""
        return self.get_raw(f"/environments/{environment_api_key}/")

    def get_project_features(self, project_id: int) -> List[dict[str, Any]]:
        """GET /api/v1/projects/{project_id}/features/"""
        return self.get_paginated(f"/projects/{project_id}/features/")

    def get_environment_featurestates(self, environment_api_key: str) -> List[dict[str, Any]]:
        """GET /api/v1/environments/{environment_api_key}/featurestates/

        Uses pagination; Flagsmith default page size is 10.
        """
        return self.get_paginated(f"/environments/{environment_api_key}/featurestates/")

    def get_project_segments(self, project_id: int) -> List[dict[str, Any]]:
        """GET /api/v1/projects/{project_id}/segments/"""
        return self.get_paginated(f"/projects/{project_id}/segments/")

    def get_feature_mv_options(self, project_id: int, feature_id: int) -> List[dict[str, Any]]:
        """GET /api/v1/projects/{project_id}/features/{feature_id}/mv-options/"""
        return self.get_paginated(f"/projects/{project_id}/features/{feature_id}/mv-options/")

    def get_feature_segments(self, environment_id: int, feature_id: int) -> List[dict[str, Any]]:
        """GET /api/v1/features/feature-segments/?environment={environment_id}&feature={feature_id}"""
        params = {"environment": environment_id, "feature": feature_id}
        return self.get_paginated("/features/feature-segments/", params=params)

