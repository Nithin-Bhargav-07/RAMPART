"""High-level Flagsmith Management API adapter for RAMPART.

Enforces:
- Read-only operations strictly (no write/mutate/delete APIs exist).
- Safe connection testing with fine-grained stage and error classification.
- Complete discovery, normalization, and deterministic fingerprinting of configurations.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.integrations.flagsmith.client import FlagsmithManagementClient
from app.integrations.flagsmith.config import FlagsmithIntegrationConfig
from app.integrations.flagsmith.exceptions import (
    FlagsmithAuthenticationError,
    FlagsmithConnectionError,
    FlagsmithIntegrationError,
    FlagsmithNotFoundError,
    FlagsmithPermissionError,
    FlagsmithServerError,
    FlagsmithSSRFError,
    FlagsmithTimeoutError,
)
from app.integrations.flagsmith.fingerprint import compute_configuration_fingerprint
from app.integrations.flagsmith.models import (
    ConnectionTestResult,
    FlagsmithConfigurationSnapshot,
    SnapshotProvenance,
    FlagsmithFeature,
    FlagsmithMultivariateOption,
    FlagsmithSegment,
)
from app.integrations.flagsmith.normalizer import FlagsmithNormalizer

logger = logging.getLogger("rampart.integrations.flagsmith.adapter")


class FlagsmithAdapter:
    """Read-only adapter for discovering and snapshotting Flagsmith configurations."""

    def __init__(
        self,
        config: FlagsmithIntegrationConfig,
        client: Optional[FlagsmithManagementClient] = None,
        normalizer: Optional[FlagsmithNormalizer] = None,
    ) -> None:
        self.config = config
        self.client = client or FlagsmithManagementClient(config)
        self.normalizer = normalizer or FlagsmithNormalizer()
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def __enter__(self) -> FlagsmithAdapter:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def test_connection(
        self,
        project_id: Optional[int] = None,
        environment_api_key: Optional[str] = None,
    ) -> ConnectionTestResult:
        """Perform a structured, multi-stage connection and permission test.

        Stages:
        1. CONNECTIVITY: Tests DNS, network reachability, and TLS handshake.
        2. AUTHENTICATION: Verifies that the Master API Key is valid via /projects/.
        3. PROJECT_ACCESS: Verifies read permissions for the specified project.
        4. ENVIRONMENT_ACCESS: Verifies read permissions for the specified environment.
        """
        details: dict[str, Any] = {
            "api_url": self.config.api_url,
            "tls_verified": self.config.verify_tls,
        }

        # Stage 1 & 2: Connectivity & Authentication
        try:
            projects = self.client.get_projects()
            details["projects_count"] = len(projects)
        except FlagsmithAuthenticationError:
            return ConnectionTestResult(
                success=False,
                stage="AUTHENTICATION",
                error_type="AUTHENTICATION_FAILED",
                message="Master API Key authentication failed. Ensure the key is valid and has not expired.",
                details=details,
            )
        except FlagsmithPermissionError:
            return ConnectionTestResult(
                success=False,
                stage="AUTHENTICATION",
                error_type="PERMISSION_DENIED",
                message="API key lacks permissions to list projects in the organization.",
                details=details,
            )
        except FlagsmithSSRFError as exc:
            return ConnectionTestResult(
                success=False,
                stage="CONNECTIVITY",
                error_type="SSRF_POLICY_BLOCKED",
                message=f"Connection blocked by SSRF security policy: {exc.message}",
                details=details,
            )
        except FlagsmithTimeoutError as exc:
            return ConnectionTestResult(
                success=False,
                stage="CONNECTIVITY",
                error_type="TIMEOUT",
                message=f"Request to Flagsmith API timed out: {exc.message}",
                details=details,
            )
        except (FlagsmithConnectionError, FlagsmithServerError) as exc:
            return ConnectionTestResult(
                success=False,
                stage="CONNECTIVITY",
                error_type="CONNECTION_FAILED",
                message=f"Could not connect to Flagsmith API: {exc.message}",
                details=details,
            )
        except FlagsmithIntegrationError as exc:
            return ConnectionTestResult(
                success=False,
                stage="CONNECTIVITY",
                error_type="INTEGRATION_ERROR",
                message=f"API error: {exc.message}",
                details=details,
            )

        # Stage 3: Project Access (if requested)
        if project_id is not None:
            try:
                project_data = self.client.get_project(project_id)
                details["project_name"] = project_data.get("name")
            except FlagsmithNotFoundError:
                return ConnectionTestResult(
                    success=False,
                    stage="PROJECT_ACCESS",
                    error_type="PROJECT_NOT_FOUND",
                    message=f"Project with ID {project_id} was not found or is inaccessible.",
                    details=details,
                )
            except FlagsmithPermissionError:
                return ConnectionTestResult(
                    success=False,
                    stage="PROJECT_ACCESS",
                    error_type="PERMISSION_DENIED",
                    message=f"API key does not have read access to project ID {project_id}.",
                    details=details,
                )
            except FlagsmithIntegrationError as exc:
                return ConnectionTestResult(
                    success=False,
                    stage="PROJECT_ACCESS",
                    error_type="PROJECT_ERROR",
                    message=f"Error accessing project: {exc.message}",
                    details=details,
                )

        # Stage 4: Environment Access (if requested)
        if environment_api_key is not None:
            try:
                env_data = self.client.get_environment(environment_api_key)
                details["environment_name"] = env_data.get("name")
                details["environment_id"] = env_data.get("id")

                # Verify environment belongs to project if both supplied
                if project_id is not None and env_data.get("project") != project_id:
                    return ConnectionTestResult(
                        success=False,
                        stage="ENVIRONMENT_ACCESS",
                        error_type="ENVIRONMENT_PROJECT_MISMATCH",
                        message=f"Environment does not belong to Project {project_id}.",
                        details=details,
                    )

                # Verify feature states are readable for this environment
                self.client.get_environment_featurestates(environment_api_key)
            except FlagsmithNotFoundError:
                return ConnectionTestResult(
                    success=False,
                    stage="ENVIRONMENT_ACCESS",
                    error_type="ENVIRONMENT_NOT_FOUND",
                    message="Environment key was not found or is inaccessible.",
                    details=details,
                )
            except FlagsmithPermissionError:
                return ConnectionTestResult(
                    success=False,
                    stage="ENVIRONMENT_ACCESS",
                    error_type="PERMISSION_DENIED",
                    message="API key does not have read access to environment feature states.",
                    details=details,
                )
            except FlagsmithIntegrationError as exc:
                return ConnectionTestResult(
                    success=False,
                    stage="ENVIRONMENT_ACCESS",
                    error_type="ENVIRONMENT_ERROR",
                    message=f"Error verifying environment feature states: {exc.message}",
                    details=details,
                )

        return ConnectionTestResult(
            success=True,
            stage="COMPLETE",
            message="Successfully verified connection, authentication, and read permissions.",
            details=details,
        )

    def get_configuration_snapshot(
        self,
        project_id: int,
        environment_api_key: str,
    ) -> FlagsmithConfigurationSnapshot:
        """Retrieve, normalize, and fingerprint complete Flagsmith configuration.

        Parameters
        ----------
        project_id : int
            Target Flagsmith project identifier.
        environment_api_key : str
            Target Flagsmith environment identifier or API key.

        Returns
        -------
        FlagsmithConfigurationSnapshot
            Normalized snapshot with deterministic SHA-256 fingerprint.
        """
        retrieved_at = datetime.now(timezone.utc)
        normalizer = FlagsmithNormalizer()

        # 1. Fetch Project
        raw_project = self.client.get_project(project_id)
        project = normalizer.normalize_project(raw_project)

        # 2. Fetch Environment
        raw_environment = self.client.get_environment(environment_api_key)
        environment = normalizer.normalize_environment(raw_environment)

        if environment.project != project.id:
            raise FlagsmithNotFoundError(
                f"Environment {environment.name} (id={environment.id}) does not belong to Project {project.name} (id={project.id})"
            )

        # 3. Fetch Features
        raw_features = self.client.get_project_features(project.id)

        # 4. Fetch Multivariate Options for features
        mv_options_by_feature: Dict[int, List[FlagsmithMultivariateOption]] = {}
        for raw_feat in raw_features:
            feat_id = int(raw_feat["id"])
            feat_type = str(raw_feat.get("type", "FLAG")).upper()
            if feat_type == "MULTIVARIATE":
                raw_mv_options = self.client.get_feature_mv_options(project.id, feat_id)
                mv_options_by_feature[feat_id] = normalizer.normalize_multivariate_options(
                    raw_mv_options,
                    feat_id,
                )

        features = normalizer.normalize_features(raw_features, mv_options_by_feature)
        features_by_id: Dict[int, FlagsmithFeature] = {f.id: f for f in features}

        # 5. Fetch Segments
        raw_segments = self.client.get_project_segments(project.id)
        segments = normalizer.normalize_segments(raw_segments)
        segments_by_id: Dict[int, FlagsmithSegment] = {s.id: s for s in segments}

        # 6. Fetch Feature-Segment Mappings for each feature
        raw_feature_segments: List[dict[str, Any]] = []
        for feature in features:
            mappings = self.client.get_feature_segments(environment.id, feature.id)
            raw_feature_segments.extend(mappings)

        feature_segments = normalizer.normalize_feature_segments(
            raw_feature_segments,
            segments_by_id,
        )

        # 7. Fetch Environment Feature States (complete pagination)
        raw_feature_states = self.client.get_environment_featurestates(environment_api_key)
        feature_states = normalizer.normalize_feature_states(
            raw_feature_states,
            use_v2_versioning=environment.use_v2_feature_versioning,
            features_by_id=features_by_id,
        )

        # 8. Evaluate Completeness and Issues
        completeness = normalizer.determine_completeness()

        # 9. Build interim snapshot to compute deterministic fingerprint
        interim_snapshot = FlagsmithConfigurationSnapshot(
            project_id=project.id,
            project_name=project.name,
            environment_id=environment.id,
            environment_name=environment.name,
            features=features,
            feature_states=feature_states,
            segments=segments,
            feature_segments=feature_segments,
            source_origin=self.client.base_url,
            retrieved_at=retrieved_at,
            adapter_version="1.0.0",
            completeness=completeness,
            issues=normalizer.issues,
            fingerprint="",
        )

        # 10. Generate canonical SHA-256 fingerprint
        fingerprint = compute_configuration_fingerprint(interim_snapshot)

        return FlagsmithConfigurationSnapshot(
            project_id=project.id,
            project_name=project.name,
            environment_id=environment.id,
            environment_name=environment.name,
            features=features,
            feature_states=feature_states,
            segments=segments,
            feature_segments=feature_segments,
            source_origin=self.client.base_url,
            retrieved_at=retrieved_at,
            adapter_version="1.0.0",
            completeness=completeness,
            issues=normalizer.issues,
            fingerprint=fingerprint,
            provenance=SnapshotProvenance.FLAGSMITH_LIVE,
        )

