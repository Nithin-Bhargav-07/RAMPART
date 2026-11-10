<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/observability/events -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/observability/events#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Getting Started](https://docs.flagsmith.com/getting-started/feature-flags)
  * [Flagsmith Concepts](https://docs.flagsmith.com/flagsmith-concepts/data-model)
  * [Managing Flags](https://docs.flagsmith.com/managing-flags/core-management)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * [Best Practices](https://docs.flagsmith.com/best-practices/flag-lifecycle)
  * [Performance](https://docs.flagsmith.com/performance/edge-proxy)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
    * [Hosting Guides](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker)
    * [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy)
    * [Core Configuration](https://docs.flagsmith.com/category/core-configuration)
    * [MCP Server](https://docs.flagsmith.com/deployment-self-hosting/mcp-server)
    * [Scaling & Performance](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling)
    * [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)
    * [Observability](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)
      * [Monitoring](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)
      * [OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry)
      * [Metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics)
      * [Events](https://docs.flagsmith.com/deployment-self-hosting/observability/events)
    * [Administration and Maintenance](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * Observability
  * Events


On this page
# Events
The Flagsmith backend emits [OpenTelemetry events](https://opentelemetry.io/docs/specs/otel/logs/data-model/#events) that can be ingested to downstream observability systems and/or a data warehouse of your choice via OTLP. To learn how to configure this, see [OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry).
## Event catalogue[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#event-catalogue "Direct link to Event catalogue")
###  `api_usage.notification.evaluated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationevaluated "Direct link to api_usagenotificationevaluated")
Logged at `info` from:
  * `api/organisations/task_helpers.py:157`


Attributes:
  * `allowed_api_calls`
  * `api_usage`
  * `api_usage_percent`
  * `matched_threshold`
  * `organisation.id`
  * `period_ends_at`
  * `period_starts_at`


###  `api_usage.notification.missing_billing_starts_at`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationmissing_billing_starts_at "Direct link to api_usagenotificationmissing_billing_starts_at")
Logged at `error` from:
  * `api/organisations/task_helpers.py:122`


Attributes:
  * `organisation.id`


###  `api_usage.notification.sent`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationsent "Direct link to api_usagenotificationsent")
Logged at `info` from:
  * `api/organisations/task_helpers.py:180`


Attributes:
  * `matched_threshold`
  * `organisation.id`


###  `app_analytics.no_analytics_database_configured`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#app_analyticsno_analytics_database_configured "Direct link to app_analyticsno_analytics_database_configured")
Logged at `warning` from:
  * `api/app_analytics/analytics_db_service.py:83`
  * `api/app_analytics/analytics_db_service.py:230`
  * `api/app_analytics/analytics_db_service.py:321`


Attributes:
  * `details`


###  `billing.seat.added`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#billingseatadded "Direct link to billingseatadded")
Logged at `info` from:
  * `api/organisations/chargebee/chargebee.py:239`


Attributes:
  * `addon.id`
  * `organisation.id`
  * `seats.new`
  * `seats.previous`
  * `subscription.id`


###  `code_references.cleanup_issues.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#code_referencescleanup_issuescreated "Direct link to code_referencescleanup_issuescreated")
Logged at `info` from:
  * `api/integrations/github/views.py:388`


Attributes:
  * `issues_created.count`
  * `organisation.id`


###  `code_references.scan.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#code_referencesscancreated "Direct link to code_referencesscancreated")
Logged at `info` from:
  * `api/projects/code_references/views.py:61`


Attributes:
  * `code_references.count`
  * `feature.count`
  * `organisation.id`


###  `cohorts.cohort.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortcreated "Direct link to cohortscohortcreated")
Logged at `info` from:
  * `api/cohorts/services.py:154`


Attributes:
  * `cohort.id`
  * `environment.id`
  * `organisation.id`
  * `project.id`
  * `segment.id`


###  `cohorts.cohort.deleted`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortdeleted "Direct link to cohortscohortdeleted")
Logged at `info` from:
  * `api/cohorts/services.py:491`


Attributes:
  * `cohort.id`
  * `environment.id`


###  `cohorts.cohort.deletion_requested`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortdeletion_requested "Direct link to cohortscohortdeletion_requested")
Logged at `info` from:
  * `api/cohorts/services.py:475`


Attributes:
  * `cohort.id`
  * `environment.id`


###  `cohorts.csv.synced`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscsvsynced "Direct link to cohortscsvsynced")
Logged at `info` from:
  * `api/cohorts/services.py:423`


Attributes:
  * `adds.count`
  * `cohort.id`
  * `cohort.version`
  * `environment.id`
  * `removes.count`
  * `unchanged.count`


###  `cohorts.membership.adds_received`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipadds_received "Direct link to cohortsmembershipadds_received")
Logged at `info` from:
  * `api/cohorts/services.py:274`


Attributes:
  * `cohort.id`
  * `deltas.count`
  * `environment.id`


###  `cohorts.membership.applied`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplied "Direct link to cohortsmembershipapplied")
Logged at `info` from:
  * `api/cohorts/services.py:105`


Attributes:
  * `adds.count`
  * `cohort.id`
  * `environment.id`
  * `removes.count`


###  `cohorts.membership.apply.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplyskipped "Direct link to cohortsmembershipapplyskipped")
Logged at `info` from:
  * `api/cohorts/tasks.py:22`


Attributes:
  * `cohort.id`
  * `reason`


###  `cohorts.membership.apply.throttled`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplythrottled "Direct link to cohortsmembershipapplythrottled")
Logged at `warning` from:
  * `api/cohorts/tasks.py:32`


Attributes:
  * `cohort.id`


###  `cohorts.membership.removals_received`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipremovals_received "Direct link to cohortsmembershipremovals_received")
Logged at `info` from:
  * `api/cohorts/services.py:299`


Attributes:
  * `cohort.id`
  * `deltas.count`
  * `environment.id`
  * `members.matched`


###  `cohorts.sync_webhook.rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortssync_webhookrejected "Direct link to cohortssync_webhookrejected")
Logged at `warning` from:
  * `api/cohorts/sync_views.py:226`


Attributes:
  * `action`
  * `environment.id`
  * `error.code`
  * `error.message`
  * `source`


###  `dynamodb.environment_document_compressed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#dynamodbenvironment_document_compressed "Direct link to dynamodbenvironment_document_compressed")
Logged at `info` from:
  * `api/environments/dynamodb/wrappers/environment_wrapper.py:93`


Attributes:
  * `environment_api_key`
  * `environment_id`


###  `experimentation.encrypted_field.decrypt_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationencrypted_fielddecrypt_failed "Direct link to experimentationencrypted_fielddecrypt_failed")
Logged at `warning` from:
  * `api/experimentation/fields.py:37`


Attributes:
  * `exc_info`


###  `experimentation.exposures.compute_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationexposurescompute_failed "Direct link to experimentationexposurescompute_failed")
Logged at `error` from:
  * `api/experimentation/tasks.py:57`


Attributes:
  * `environment.id`
  * `exc_info`
  * `experiment.id`
  * `feature.id`
  * `organisation.id`


###  `experimentation.exposures.compute_unsupported`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationexposurescompute_unsupported "Direct link to experimentationexposurescompute_unsupported")
Logged at `warning` from:
  * `api/experimentation/tasks.py:47`


Attributes:
  * `environment.id`
  * `experiment.id`
  * `organisation.id`
  * `warehouse.type`


###  `experimentation.results.compute_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationresultscompute_failed "Direct link to experimentationresultscompute_failed")
Logged at `error` from:
  * `api/experimentation/tasks.py:105`


Attributes:
  * `environment.id`
  * `exc_info`
  * `experiment.id`
  * `organisation.id`


###  `experimentation.results.compute_unsupported`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationresultscompute_unsupported "Direct link to experimentationresultscompute_unsupported")
Logged at `warning` from:
  * `api/experimentation/tasks.py:95`


Attributes:
  * `environment.id`
  * `experiment.id`
  * `organisation.id`
  * `warehouse.type`


###  `experimentation.rollout.applied`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationrolloutapplied "Direct link to experimentationrolloutapplied")
Logged at `info` from:
  * `api/experimentation/services.py:1081`


Attributes:
  * `audience.match`
  * `audience.segment_ids`
  * `audience.segments_count`
  * `author.api_key_id`
  * `author.id`
  * `environment.id`
  * `experiment.id`
  * `feature.id`
  * `rollout.percentage`


###  `experimentation.rollout.superseded`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationrolloutsuperseded "Direct link to experimentationrolloutsuperseded")
Logged at `info` from:
  * `api/experimentation/services.py:672`


Attributes:
  * `environment.id`
  * `experiment.id`
  * `feature.id`
  * `superseded_experiment.id`


###  `experimentation.sdk_events.rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationsdk_eventsrejected "Direct link to experimentationsdk_eventsrejected")
Logged at `warning` from:
  * `api/experimentation/services.py:222`


Attributes:
  * `environment.id`
  * `rejected_events.count`
  * `rejected_events.fields`
  * `submitted_events.count`


###  `feature_health.feature_health_event_dismissal_not_supported`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthfeature_health_event_dismissal_not_supported "Direct link to feature_healthfeature_health_event_dismissal_not_supported")
Logged at `warning` from:
  * `api/features/feature_health/services.py:127`


Attributes:
  * `feature_health_event_external_id`
  * `feature_health_event_id`
  * `feature_health_event_type`
  * `provider_name`


###  `feature_health.feature_health_provider_error`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthfeature_health_provider_error "Direct link to feature_healthfeature_health_provider_error")
Logged at `error` from:
  * `api/features/feature_health/services.py:50`


Attributes:
  * `exc_info`
  * `provider_id`
  * `provider_name`


###  `feature_health.invalid_feature_health_webhook_path_requested`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthinvalid_feature_health_webhook_path_requested "Direct link to feature_healthinvalid_feature_health_webhook_path_requested")
Logged at `warning` from:
  * `api/features/feature_health/providers/services.py:30`


Attributes:
  * `path`


###  `feature_lifecycle.summarised`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_lifecyclesummarised "Direct link to feature_lifecyclesummarised")
Logged at `info` from:
  * `api/features/feature_lifecycle/views.py:53`


Attributes:
  * `environment.id`
  * `organisation.id`


###  `features.dependencies.create_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciescreate_failed "Direct link to featuresdependenciescreate_failed")
Logged at `info` from:
  * `api/features/dependencies/services.py:212`
  * `api/features/dependencies/services.py:498`
  * `api/features/dependencies/services.py:503`
  * `api/features/dependencies/services.py:513`
  * `api/features/dependencies/services.py:570`
  * `api/features/dependencies/services.py:573`


Attributes:
  * `environment.key`
  * `feature.name`
  * `organisation.id`
  * `prerequisite_feature.name`
  * `project.id`


###  `features.dependencies.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciescreated "Direct link to featuresdependenciescreated")
Logged at `info` from:
  * `api/features/dependencies/services.py:138`


Attributes:
  * `environment.key`
  * `feature.name`
  * `organisation.id`
  * `prerequisite_feature.name`
  * `project.id`


###  `features.dependencies.delete_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciesdelete_failed "Direct link to featuresdependenciesdelete_failed")
Logged at `info` from:
  * `api/features/dependencies/services.py:645`
  * `api/features/dependencies/services.py:659`


Attributes:
  * `environment.key`
  * `feature.name`
  * `organisation.id`
  * `prerequisite_feature.name`
  * `project.id`


###  `features.dependencies.deleted`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciesdeleted "Direct link to featuresdependenciesdeleted")
Logged at `info` from:
  * `api/features/dependencies/services.py:110`
  * `api/features/dependencies/services.py:136`


Attributes:
  * `environment.key`
  * `feature.name`
  * `organisation.id`
  * `prerequisite_feature.name`
  * `project.id`


###  `features.flag.staged`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagstaged "Direct link to featuresflagstaged")
Logged at `info` from:
  * `api/features/future/services.py:463`


Attributes:
  * `change_request.id`
  * `environment.id`
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `segment_overrides.created.segment.ids`
  * `segment_overrides.deleted.segment.ids`


###  `features.flag.update_rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagupdate_rejected "Direct link to featuresflagupdate_rejected")
Logged at `warning` from:
  * `api/features/future/views.py:36`


Attributes:
  * `environment.id`
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `reason`


###  `features.flag.updated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagupdated "Direct link to featuresflagupdated")
Logged at `info` from:
  * `api/features/future/services.py:559`
  * `api/features/future/services.py:628`


Attributes:
  * `environment.id`
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `segment_overrides.created.segment.ids`
  * `segment_overrides.deleted.segment.ids`
  * `segment_overrides.updated.segment.ids`


###  `features.version.publish_rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresversionpublish_rejected "Direct link to featuresversionpublish_rejected")
Logged at `warning` from:
  * `api/features/versioning/views.py:60`


Attributes:
  * `environment.id`
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `reason`


###  `gitlab.api_call.failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabapi_callfailed "Direct link to gitlabapi_callfailed")
Logged at `error` from:
  * `api/integrations/gitlab/views/browse_gitlab.py:59`


Attributes:
  * `exc_info`
  * `organisation.id`
  * `project.id`


###  `gitlab.comment.post_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabcommentpost_failed "Direct link to gitlabcommentpost_failed")
Logged at `warning` from:
  * `api/integrations/gitlab/services/comments.py:69`


Attributes:
  * `exc_info`
  * `feature.id`
  * `gitlab.project.path`
  * `gitlab.resource.iid`
  * `organisation.id`
  * `project.id`


###  `gitlab.comment.posted`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabcommentposted "Direct link to gitlabcommentposted")
Logged at `info` from:
  * `api/integrations/gitlab/services/comments.py:71`


Attributes:
  * `feature.id`
  * `gitlab.project.path`
  * `gitlab.resource.iid`
  * `organisation.id`
  * `project.id`


###  `gitlab.configuration.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabconfigurationcreated "Direct link to gitlabconfigurationcreated")
Logged at `info` from:
  * `api/integrations/gitlab/views/configuration.py:26`


Attributes:
  * `gitlab_instance_url`
  * `organisation.id`
  * `project.id`


###  `gitlab.configuration.updated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabconfigurationupdated "Direct link to gitlabconfigurationupdated")
Logged at `info` from:
  * `api/integrations/gitlab/views/configuration.py:34`


Attributes:
  * `gitlab_instance_url`
  * `organisation.id`
  * `project.id`


###  `gitlab.label.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelcreated "Direct link to gitlablabelcreated")
Logged at `info` from:
  * `api/integrations/gitlab/services/labels.py:66`


Attributes:
  * `feature.id`
  * `gitlab_project.path`
  * `organisation.id`
  * `project.id`
  * `resource.iid`
  * `resource.type`


###  `gitlab.label.failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelfailed "Direct link to gitlablabelfailed")
Logged at `exception` from:
  * `api/integrations/gitlab/services/labels.py:76`


Attributes:
  * `feature.id`
  * `gitlab_project.path`
  * `organisation.id`
  * `project.id`
  * `resource.iid`
  * `resource.type`


###  `gitlab.label.removal_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelremoval_failed "Direct link to gitlablabelremoval_failed")
Logged at `exception` from:
  * `api/integrations/gitlab/tasks.py:189`


Attributes:
  * `feature.id`
  * `gitlab_project.path`
  * `project.id`
  * `resource.iid`
  * `resource.type`


###  `gitlab.label.removed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelremoved "Direct link to gitlablabelremoved")
Logged at `info` from:
  * `api/integrations/gitlab/tasks.py:187`


Attributes:
  * `feature.id`
  * `gitlab_project.path`
  * `project.id`
  * `resource.iid`
  * `resource.type`


###  `gitlab.resource.linked`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabresourcelinked "Direct link to gitlabresourcelinked")
Logged at `info` from:
  * `api/integrations/vcs/services.py:38`


Attributes:
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `resource.type`


###  `gitlab.resource.unlinked`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabresourceunlinked "Direct link to gitlabresourceunlinked")
Logged at `info` from:
  * `api/integrations/vcs/services.py:73`


Attributes:
  * `feature.id`
  * `organisation.id`
  * `project.id`
  * `resource.type`


###  `gitlab.webhook.deregistered`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookderegistered "Direct link to gitlabwebhookderegistered")
Logged at `info` from:
  * `api/integrations/gitlab/services/webhooks.py:157`


Attributes:
  * `gitlab.hook.id`
  * `gitlab.project.id`
  * `organisation.id`
  * `project.id`


###  `gitlab.webhook.deregistration_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookderegistration_failed "Direct link to gitlabwebhookderegistration_failed")
Logged at `warning` from:
  * `api/integrations/gitlab/services/webhooks.py:150`


Attributes:
  * `exc_info`
  * `gitlab.hook.id`
  * `gitlab.project.id`
  * `organisation.id`
  * `project.id`


###  `gitlab.webhook.processed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookprocessed "Direct link to gitlabwebhookprocessed")
Logged at `info` from:
  * `api/integrations/gitlab/views/webhook.py:35`


Attributes:
  * `action`
  * `object_kind`
  * `organisation.id`
  * `project.id`


###  `gitlab.webhook.registered`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookregistered "Direct link to gitlabwebhookregistered")
Logged at `info` from:
  * `api/integrations/gitlab/services/webhooks.py:110`


Attributes:
  * `gitlab.hook.id`
  * `gitlab.project.id`
  * `gitlab.project.path`
  * `organisation.id`
  * `project.id`


###  `gitlab.webhook.registration_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookregistration_failed "Direct link to gitlabwebhookregistration_failed")
Logged at `error` from:
  * `api/integrations/gitlab/services/webhooks.py:95`


Attributes:
  * `exc_info`
  * `gitlab.project.path`
  * `organisation.id`
  * `project.id`


###  `launch_darkly.import_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#launch_darklyimport_failed "Direct link to launch_darklyimport_failed")
Logged at `exception` from:
  * `api/integrations/launch_darkly/tasks.py:36`


Attributes:
  * `import_request_id`
  * `ld_project_key`
  * `organisation_id`
  * `project_id`


###  `launch_darkly.import_rate_limit_reached`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#launch_darklyimport_rate_limit_reached "Direct link to launch_darklyimport_rate_limit_reached")
Logged at `warning` from:
  * `api/integrations/launch_darkly/tasks.py:26`


Attributes:
  * `error_message`
  * `import_request_id`
  * `ld_project_key`
  * `organisation_id`
  * `project_id`
  * `retry_at`


###  `mcp.tool.called`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#mcptoolcalled "Direct link to mcptoolcalled")
Logged at `info` from:
  * `api/telemetry/middleware.py:38`
  * `api/telemetry/middleware.py:40`


Attributes:
  * `organisation.id`


###  `oauth2_metadata.registration.rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#oauth2_metadataregistrationrejected "Direct link to oauth2_metadataregistrationrejected")
Logged at `error` from:
  * `api/oauth2_metadata/views.py:171`


Attributes:
  * `client.name`
  * `error`
  * `error_description`
  * `redirect_uris`
  * `user_agent`


###  `onboarding.environment.already_evaluated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#onboardingenvironmentalready_evaluated "Direct link to onboardingenvironmentalready_evaluated")
Logged at `info` from:
  * `api/environments/onboarding/services.py:26`


Attributes:
  * `environment.id`
  * `organisation.id`
  * `project.id`
  * `sdk.label`


###  `onboarding.environment.first_evaluated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#onboardingenvironmentfirst_evaluated "Direct link to onboardingenvironmentfirst_evaluated")
Logged at `info` from:
  * `api/environments/onboarding/services.py:45`


Attributes:
  * `environment.id`
  * `organisation.id`
  * `project.id`
  * `sdk.label`


###  `organisations.billing_term.stale`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#organisationsbilling_termstale "Direct link to organisationsbilling_termstale")
Logged at `warning` from:
  * `api/organisations/models.py:614`


Attributes:
  * `billing_term.ends_at`
  * `billing_term.starts_at`
  * `organisation.id`


###  `platform_hub.no_analytics_database_configured`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#platform_hubno_analytics_database_configured "Direct link to platform_hubno_analytics_database_configured")
Logged at `warning` from:
  * `api/platform_hub/services.py:116`
  * `api/platform_hub/services.py:206`
  * `api/platform_hub/services.py:428`


Attributes:
###  `segment_membership.compute.segment.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipcomputesegmentskipped "Direct link to segment_membershipcomputesegmentskipped")
Logged at `error` from:
  * `api/segment_membership/services.py:149`


Attributes:
  * `project.id`
  * `reason`
  * `segment.id`


###  `segment_membership.members.segment.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipmemberssegmentskipped "Direct link to segment_membershipmemberssegmentskipped")
Logged at `error` from:
  * `api/segment_membership/services.py:215`


Attributes:
  * `reason`
  * `segment.id`


###  `segment_membership.refresh.project.completed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectcompleted "Direct link to segment_membershiprefreshprojectcompleted")
Logged at `info` from:
  * `api/segment_membership/tasks.py:272`


Attributes:
  * `membership_counts.count`
  * `project.id`
  * `stale_counts.count`


###  `segment_membership.refresh.project.failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectfailed "Direct link to segment_membershiprefreshprojectfailed")
Logged at `exception` from:
  * `api/segment_membership/tasks.py:245`


Attributes:
  * `project.id`


###  `segment_membership.refresh.project.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectskipped "Direct link to segment_membershiprefreshprojectskipped")
Logged at `info` from:
  * `api/segment_membership/tasks.py:212`
  * `api/segment_membership/tasks.py:224`


Attributes:
  * `project.id`
  * `reason`
  * `stale_counts.count`


###  `segment_membership.seed.environment.completed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedenvironmentcompleted "Direct link to segment_membershipseedenvironmentcompleted")
Logged at `info` from:
  * `api/segment_membership/tasks.py:127`


Attributes:
  * `environment.id`
  * `organisation.id`
  * `project.id`
  * `rows.count`


###  `segment_membership.seed.environment.failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedenvironmentfailed "Direct link to segment_membershipseedenvironmentfailed")
Logged at `exception` from:
  * `api/segment_membership/tasks.py:120`


Attributes:
  * `environment.id`
  * `organisation.id`
  * `project.id`


###  `segment_membership.seed.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedskipped "Direct link to segment_membershipseedskipped")
Logged at `warning` from:
  * `api/segment_membership/tasks.py:70`
  * `api/segment_membership/tasks.py:75`
  * `api/segment_membership/tasks.py:80`


Attributes:
  * `organisation.id`
  * `reason`


###  `segments.delete_rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsdelete_rejected "Direct link to segmentsdelete_rejected")
Logged at `warning` from:
  * `api/segments/views.py:296`


Attributes:
  * `organisation.id`
  * `project.id`
  * `reason`
  * `segment.id`


###  `segments.serializers.segment_revision_created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsserializerssegment_revision_created "Direct link to segmentsserializerssegment_revision_created")
Logged at `info` from:
  * `api/segments/serializers.py:244`


Attributes:
  * `revision_id`
  * `segment_id`


###  `segments.update_rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsupdate_rejected "Direct link to segmentsupdate_rejected")
Logged at `warning` from:
  * `api/segments/views.py:268`


Attributes:
  * `organisation.id`
  * `project.id`
  * `reason`
  * `segment.id`


###  `sentry_change_tracking.integration_error`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingintegration_error "Direct link to sentry_change_trackingintegration_error")
Logged at `warning` from:
  * `api/integrations/sentry/change_tracking.py:109`


Attributes:
  * `feature_name`
  * `sentry_action`
  * `sentry_response_body`
  * `sentry_response_status`


###  `sentry_change_tracking.request_failure`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingrequest_failure "Direct link to sentry_change_trackingrequest_failure")
Logged at `warning` from:
  * `api/integrations/sentry/change_tracking.py:99`


Attributes:
  * `error`
  * `feature_name`
  * `sentry_action`


###  `sentry_change_tracking.sending`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingsending "Direct link to sentry_change_trackingsending")
Logged at `debug` from:
  * `api/integrations/sentry/change_tracking.py:84`


Attributes:
  * `feature_name`
  * `headers`
  * `payload`
  * `sentry_action`
  * `url`


###  `sentry_change_tracking.success`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingsuccess "Direct link to sentry_change_trackingsuccess")
Logged at `info` from:
  * `api/integrations/sentry/change_tracking.py:106`


Attributes:
  * `feature_name`
  * `sentry_action`


###  `trust_relationships.created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipscreated "Direct link to trust_relationshipscreated")
Logged at `info` from:
  * `api/trust_relationships/services.py:63`


Attributes:
  * `organisation.id`
  * `trust_relationship.id`
  * `trust_relationship.issuer`


###  `trust_relationships.deleted`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipsdeleted "Direct link to trust_relationshipsdeleted")
Logged at `info` from:
  * `api/trust_relationships/services.py:109`


Attributes:
  * `organisation.id`
  * `trust_relationship.id`


###  `trust_relationships.token.exchanged`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipstokenexchanged "Direct link to trust_relationshipstokenexchanged")
Logged at `info` from:
  * `api/trust_relationships/services.py:234`


Attributes:
  * `organisation.id`
  * `token.sub`
  * `trust_relationship.id`


###  `trust_relationships.token.rejected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipstokenrejected "Direct link to trust_relationshipstokenrejected")
Logged at `info` from:
  * `api/trust_relationships/services.py:172`
  * `api/trust_relationships/services.py:176`
  * `api/trust_relationships/services.py:186`
  * `api/trust_relationships/services.py:203`
  * `api/trust_relationships/services.py:208`
  * `api/trust_relationships/services.py:224`
  * `api/trust_relationships/services.py:229`


Attributes:
  * `reason`
  * `token.issuer`


###  `trust_relationships.updated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipsupdated "Direct link to trust_relationshipsupdated")
Logged at `info` from:
  * `api/trust_relationships/services.py:94`


Attributes:
  * `organisation.id`
  * `trust_relationship.id`
  * `trust_relationship.issuer`


###  `usage_reporting.run.skipped`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingrunskipped "Direct link to usage_reportingrunskipped")
Logged at `debug` from:
  * `api/organisations/usage_reporting/services.py:60`
  * `api/organisations/usage_reporting/services.py:63`


Attributes:
  * `reason`


###  `usage_reporting.snapshot.errored`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshoterrored "Direct link to usage_reportingsnapshoterrored")
Logged at `exception` from:
  * `api/organisations/usage_reporting/services.py:75`


Attributes:
###  `usage_reporting.snapshot.push_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshotpush_failed "Direct link to usage_reportingsnapshotpush_failed")
Logged at `warning` from:
  * `api/organisations/usage_reporting/services.py:55`


Attributes:
  * `status_code`


###  `usage_reporting.snapshot.pushed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshotpushed "Direct link to usage_reportingsnapshotpushed")
Logged at `info` from:
  * `api/organisations/usage_reporting/services.py:53`


Attributes:
  * `status_code`


###  `warehouse.connection.connected`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionconnected "Direct link to warehouseconnectionconnected")
Logged at `info` from:
  * `api/experimentation/services.py:1257`


Attributes:
  * `environment.id`
  * `organisation.id`


###  `warehouse.connection.event_names_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionevent_names_failed "Direct link to warehouseconnectionevent_names_failed")
Logged at `warning` from:
  * `api/experimentation/warehouses/clickhouse.py:298`
  * `api/experimentation/warehouses/flagsmith.py:182`
  * `api/experimentation/warehouses/postgres.py:444`


Attributes:
  * `environment.id`
  * `environment.key`
  * `exc_info`


###  `warehouse.connection.event_stats_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionevent_stats_failed "Direct link to warehouseconnectionevent_stats_failed")
Logged at `warning` from:
  * `api/experimentation/warehouses/clickhouse.py:337`
  * `api/experimentation/warehouses/postgres.py:483`


Attributes:
  * `environment.id`
  * `exc_info`


###  `warehouse.connection.test_event_sent`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectiontest_event_sent "Direct link to warehouseconnectiontest_event_sent")
Logged at `info` from:
  * `api/experimentation/services.py:1200`


Attributes:
  * `environment.id`
  * `organisation.id`


###  `warehouse.connection.verification_failed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionverification_failed "Direct link to warehouseconnectionverification_failed")
Logged at `warning` from:
  * `api/experimentation/services.py:1232`


Attributes:
  * `environment.id`
  * `exc_info`
  * `organisation.id`


###  `warehouse.connection.verification_succeeded`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionverification_succeeded "Direct link to warehouseconnectionverification_succeeded")
Logged at `info` from:
  * `api/experimentation/services.py:1242`


Attributes:
  * `environment.id`
  * `organisation.id`


###  `warehouse.srm.overallocated`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehousesrmoverallocated "Direct link to warehousesrmoverallocated")
Logged at `error` from:
  * `api/experimentation/services.py:461`


Attributes:
  * `environment.id`
  * `experiment.id`
  * `feature.id`


###  `warehouse.srm.unkeyed_variant`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehousesrmunkeyed_variant "Direct link to warehousesrmunkeyed_variant")
Logged at `error` from:
  * `api/experimentation/services.py:447`


Attributes:
  * `environment.id`
  * `experiment.id`
  * `feature.id`


###  `workflows.change_request.committed`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowschange_requestcommitted "Direct link to workflowschange_requestcommitted")
Logged at `info` from:
  * `api/core/workflows_services.py:49`


Attributes:
  * `environment.id`
  * `feature_states.count`
  * `organisation.id`


###  `workflows.missing_live_segment`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowsmissing_live_segment "Direct link to workflowsmissing_live_segment")
Logged at `warning` from:
  * `api/core/workflows_services.py:133`


Attributes:
  * `draft_segment`


###  `workflows.segment_revision_created`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowssegment_revision_created "Direct link to workflowssegment_revision_created")
Logged at `info` from:
  * `api/core/workflows_services.py:138`


Attributes:
  * `revision_id`
  * `segment_id`


[Previous Metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics)[Next Upgrades and Rollbacks](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)
  * [Event catalogue](https://docs.flagsmith.com/deployment-self-hosting/observability/events#event-catalogue)
    * [`api_usage.notification.evaluated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationevaluated)
    * [`api_usage.notification.missing_billing_starts_at`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationmissing_billing_starts_at)
    * [`api_usage.notification.sent`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#api_usagenotificationsent)
    * [`app_analytics.no_analytics_database_configured`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#app_analyticsno_analytics_database_configured)
    * [`billing.seat.added`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#billingseatadded)
    * [`code_references.cleanup_issues.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#code_referencescleanup_issuescreated)
    * [`code_references.scan.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#code_referencesscancreated)
    * [`cohorts.cohort.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortcreated)
    * [`cohorts.cohort.deleted`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortdeleted)
    * [`cohorts.cohort.deletion_requested`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscohortdeletion_requested)
    * [`cohorts.csv.synced`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortscsvsynced)
    * [`cohorts.membership.adds_received`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipadds_received)
    * [`cohorts.membership.applied`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplied)
    * [`cohorts.membership.apply.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplyskipped)
    * [`cohorts.membership.apply.throttled`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipapplythrottled)
    * [`cohorts.membership.removals_received`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortsmembershipremovals_received)
    * [`cohorts.sync_webhook.rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#cohortssync_webhookrejected)
    * [`dynamodb.environment_document_compressed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#dynamodbenvironment_document_compressed)
    * [`experimentation.encrypted_field.decrypt_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationencrypted_fielddecrypt_failed)
    * [`experimentation.exposures.compute_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationexposurescompute_failed)
    * [`experimentation.exposures.compute_unsupported`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationexposurescompute_unsupported)
    * [`experimentation.results.compute_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationresultscompute_failed)
    * [`experimentation.results.compute_unsupported`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationresultscompute_unsupported)
    * [`experimentation.rollout.applied`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationrolloutapplied)
    * [`experimentation.rollout.superseded`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationrolloutsuperseded)
    * [`experimentation.sdk_events.rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#experimentationsdk_eventsrejected)
    * [`feature_health.feature_health_event_dismissal_not_supported`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthfeature_health_event_dismissal_not_supported)
    * [`feature_health.feature_health_provider_error`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthfeature_health_provider_error)
    * [`feature_health.invalid_feature_health_webhook_path_requested`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_healthinvalid_feature_health_webhook_path_requested)
    * [`feature_lifecycle.summarised`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#feature_lifecyclesummarised)
    * [`features.dependencies.create_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciescreate_failed)
    * [`features.dependencies.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciescreated)
    * [`features.dependencies.delete_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciesdelete_failed)
    * [`features.dependencies.deleted`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresdependenciesdeleted)
    * [`features.flag.staged`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagstaged)
    * [`features.flag.update_rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagupdate_rejected)
    * [`features.flag.updated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresflagupdated)
    * [`features.version.publish_rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#featuresversionpublish_rejected)
    * [`gitlab.api_call.failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabapi_callfailed)
    * [`gitlab.comment.post_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabcommentpost_failed)
    * [`gitlab.comment.posted`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabcommentposted)
    * [`gitlab.configuration.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabconfigurationcreated)
    * [`gitlab.configuration.updated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabconfigurationupdated)
    * [`gitlab.label.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelcreated)
    * [`gitlab.label.failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelfailed)
    * [`gitlab.label.removal_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelremoval_failed)
    * [`gitlab.label.removed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlablabelremoved)
    * [`gitlab.resource.linked`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabresourcelinked)
    * [`gitlab.resource.unlinked`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabresourceunlinked)
    * [`gitlab.webhook.deregistered`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookderegistered)
    * [`gitlab.webhook.deregistration_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookderegistration_failed)
    * [`gitlab.webhook.processed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookprocessed)
    * [`gitlab.webhook.registered`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookregistered)
    * [`gitlab.webhook.registration_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#gitlabwebhookregistration_failed)
    * [`launch_darkly.import_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#launch_darklyimport_failed)
    * [`launch_darkly.import_rate_limit_reached`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#launch_darklyimport_rate_limit_reached)
    * [`mcp.tool.called`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#mcptoolcalled)
    * [`oauth2_metadata.registration.rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#oauth2_metadataregistrationrejected)
    * [`onboarding.environment.already_evaluated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#onboardingenvironmentalready_evaluated)
    * [`onboarding.environment.first_evaluated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#onboardingenvironmentfirst_evaluated)
    * [`organisations.billing_term.stale`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#organisationsbilling_termstale)
    * [`platform_hub.no_analytics_database_configured`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#platform_hubno_analytics_database_configured)
    * [`segment_membership.compute.segment.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipcomputesegmentskipped)
    * [`segment_membership.members.segment.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipmemberssegmentskipped)
    * [`segment_membership.refresh.project.completed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectcompleted)
    * [`segment_membership.refresh.project.failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectfailed)
    * [`segment_membership.refresh.project.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershiprefreshprojectskipped)
    * [`segment_membership.seed.environment.completed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedenvironmentcompleted)
    * [`segment_membership.seed.environment.failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedenvironmentfailed)
    * [`segment_membership.seed.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segment_membershipseedskipped)
    * [`segments.delete_rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsdelete_rejected)
    * [`segments.serializers.segment_revision_created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsserializerssegment_revision_created)
    * [`segments.update_rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#segmentsupdate_rejected)
    * [`sentry_change_tracking.integration_error`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingintegration_error)
    * [`sentry_change_tracking.request_failure`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingrequest_failure)
    * [`sentry_change_tracking.sending`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingsending)
    * [`sentry_change_tracking.success`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#sentry_change_trackingsuccess)
    * [`trust_relationships.created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipscreated)
    * [`trust_relationships.deleted`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipsdeleted)
    * [`trust_relationships.token.exchanged`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipstokenexchanged)
    * [`trust_relationships.token.rejected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipstokenrejected)
    * [`trust_relationships.updated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#trust_relationshipsupdated)
    * [`usage_reporting.run.skipped`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingrunskipped)
    * [`usage_reporting.snapshot.errored`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshoterrored)
    * [`usage_reporting.snapshot.push_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshotpush_failed)
    * [`usage_reporting.snapshot.pushed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#usage_reportingsnapshotpushed)
    * [`warehouse.connection.connected`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionconnected)
    * [`warehouse.connection.event_names_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionevent_names_failed)
    * [`warehouse.connection.event_stats_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionevent_stats_failed)
    * [`warehouse.connection.test_event_sent`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectiontest_event_sent)
    * [`warehouse.connection.verification_failed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionverification_failed)
    * [`warehouse.connection.verification_succeeded`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehouseconnectionverification_succeeded)
    * [`warehouse.srm.overallocated`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehousesrmoverallocated)
    * [`warehouse.srm.unkeyed_variant`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#warehousesrmunkeyed_variant)
    * [`workflows.change_request.committed`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowschange_requestcommitted)
    * [`workflows.missing_live_segment`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowsmissing_live_segment)
    * [`workflows.segment_revision_created`](https://docs.flagsmith.com/deployment-self-hosting/observability/events#workflowssegment_revision_created)


Flagsmith
  * [Flagsmith.com](https://flagsmith.com/)
  * [X](https://x.com/getflagsmith)


Open Source
  * [GitHub](https://github.com/Flagsmith)
  * [Discord](https://discord.gg/hFhxNtXzgm)


More
  * [Blog](https://flagsmith.com/blog/)
  * [Podcast](https://flagsmith.com/podcast/)
  * [Status and Uptime](https://status.flagsmith.com/)


How-to guides
  * [.NET](https://www.flagsmith.com/blog/net-feature-flag)
  * [Angular](https://www.flagsmith.com/blog/angular-feature-flag)
  * [Flutter](https://www.flagsmith.com/blog/flutter-feature-flags)
  * [Golang](https://www.flagsmith.com/blog/golang-feature-flag)
  * [Java](https://www.flagsmith.com/blog/java-feature-toggle)
  * [JavaScript](https://www.flagsmith.com/blog/javascript-feature-flags)
  * [Kotlin/Android](https://www.flagsmith.com/blog/feature-flags-android)
  * [Node.js](https://www.flagsmith.com/blog/nodejs-feature-flags)
  * [PHP](https://www.flagsmith.com/blog/php-feature-flags)
  * [Python](https://www.flagsmith.com/blog/python-feature-flag)
  * [React Native](https://www.flagsmith.com/blog/update-your-react-native-app-using-remote-config)
  * [Ruby](https://www.flagsmith.com/blog/ruby-feature-flags)
  * [Spring Boot](https://www.flagsmith.com/blog/spring-boot-feature-flags)
  * [Swift/iOS](https://www.flagsmith.com/blog/swift-ios-feature-flags)


Copyright © 2026 Bullet Train Ltd. Built with Docusaurus.