<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#__docusaurus_skipToContent_fallback)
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
      * [Initial Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup)
      * [Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables)
      * [Email Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/email-setup)
      * [Enterprise Licence](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/licence)
      * [Caching Strategies](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies)
      * [Running Flagsmith on Flagsmith](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/running-flagsmith-on-flagsmith)
    * [MCP Server](https://docs.flagsmith.com/deployment-self-hosting/mcp-server)
    * [Scaling & Performance](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling)
    * [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)
    * [Observability](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)
    * [Administration and Maintenance](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Core Configuration](https://docs.flagsmith.com/category/core-configuration)
  * Environment Variables


On this page
# Environment Variables
This page provides a comprehensive reference for all the environment variables you can use to configure your self-hosted Flagsmith instance. You'll find variables for both the API and the frontend, along with a brief description of what each one does. Use this as a handy guide when setting up or tweaking your deployment, whether you're running locally, in the cloud, or on Kubernetes. If you're not sure what a particular variable does, or whether you need to set it, check the relevant section below for more details.
## API Environment Variables[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#api-environment-variables "Direct link to API Environment Variables")
  * `DJANGO_ALLOWED_HOSTS`: Comma-separated list of domains that can access the API. Alternatively `*` to allow any.
  * `DATABASE_URL`: The URL of your PostgreSQL database. Both `postgres://` and `postgresql://` schemas are supported.
  * `DJANGO_DB_CONN_MAX_AGE`: Lifetime of a database connection, in seconds. Defaults to `60`. Set to `-1` to close the connection at the end of each request (Django's default behaviour). See [Django's `CONN_MAX_AGE` docs](https://docs.djangoproject.com/en/stable/ref/databases/#persistent-connections).
  * `DJANGO_DB_CONN_HEALTH_CHECKS`: If `True`, persistent database connections are health checked before being reused. Defaults to `False`. See [Django's `CONN_HEALTH_CHECKS` docs](https://docs.djangoproject.com/en/stable/ref/settings/#std-setting-CONN_HEALTH_CHECKS).
  * `REDIS_URL`: The URL of your Redis instance.
  * `ENV`: The environment the application is running in, e.g. "prod".
  * `SENTRY_DSN`: If you want to send errors to Sentry, specify the DSN here.
  * `SENTRY_TRACE_SAMPLE_RATE`: The percentage of transactions to trace in Sentry. See [Sentry's documentation](https://docs.sentry.io/platforms/python/performance/instrumentation/django/#configure) for more info.
  * `LOG_LEVEL`: The log level to output at. One of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`.
  * `LOG_FORMAT`: The format to use for logging. One of `generic` or `json`.
  * `DJANGO_SECRET_KEY`: A long, random and unique string used for cryptographic signing.
  * `ACCESS_LOG_LOCATION`: The location to store web logs generated by Gunicorn if running as a Docker container. If not set, no logs will be stored. If set to `-`, the logs will be sent to `stdout`.
  * `DJANGO_SETTINGS_MODULE`: Python path to settings file for the given environment, e.g. "app.settings.develop"
  * `ALLOW_ADMIN_INITIATION_VIA_CLI`: Enables the `bootstrap` management command which creates default admin user, organisation, and project. `bootstrap` runs on startup with `migrate-and-serve` only; see [Initial Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#automatically-on-startup).
  * `ADMIN_EMAIL`: Email to use for the default superuser creation.
  * `ORGANISATION_NAME`: Organisation name to use for the default organisation.
  * `PROJECT_NAME`: Project name to use for the default project.
  * `ENABLE_GZIP_COMPRESSION`: If Django should gzip compress HTTP responses. Defaults to `False`.
  * `TRUST_RELATIONSHIP_ACCESS_TOKEN_LIFETIME_SECONDS`: Lifetime of access tokens minted by the OIDC trust relationship token exchange. Defaults to `3600`.
  * `OIDC_TOKEN_EXCHANGE_THROTTLE_RATE`: Rate limit for the OIDC token exchange endpoint. Defaults to `60/min`.
  * `GOOGLE_ANALYTICS_KEY`: If Google Analytics is required, add your tracking code.
  * `GOOGLE_SERVICE_ACCOUNT`: Service account JSON for accessing the Google API, used for getting usage of an organisation - needs access to analytics.readonly scope.
  * `INFLUXDB_TOKEN`: If you want to send API events to InfluxDB, specify this write token.
  * `INFLUXDB_URL`: The URL for your InfluxDB database.
  * `INFLUXDB_ORG`: The organisation string for your InfluxDB API call.
  * `EXPERIMENTATION_ENABLED`: Set to `true` to turn on experiments and warehouse connections. Defaults to `false`. See [Self-Hosting and Open Source](https://docs.flagsmith.com/experimentation/self-hosting).
  * `WAREHOUSE_CREDENTIALS_SECRET`: Secret used to encrypt warehouse connection credentials. Warehouse delivery must use the same value. Changing it makes saved credentials unreadable.
  * `GA_TABLE_ID`: GA table ID (view) to query when looking for organisation usage.
  * `USER_CREATE_PERMISSIONS`: Set the permissions for creating new users, using a comma-separated list of djoser or rest_framework permissions. Use this to turn off public user creation for self-hosting. e.g. `'djoser.permissions.CurrentUserOrAdmin'`. Defaults to `'rest_framework.permissions.AllowAny'`.
  * `ALLOW_REGISTRATION_WITHOUT_INVITE`: Determines whether users can register without an invite. Defaults to True. Set to False or 0 to disable. Note that if disabled, new users must be invited via email.
  * `PREVENT_SIGNUP`: Determines whether to prevent new signups.
  * `ENABLE_EMAIL_ACTIVATION`: New user registration will go via email activation flow, default False.
  * `OTEL_EXPORTER_OTLP_ENDPOINT`: Base OTLP/HTTP endpoint (e.g. `http://collector:4318`). If unset, OTel is disabled. See [OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry).
  * `OTEL_SERVICE_NAME`: The `service.name` resource attribute attached to all OTel telemetry. Defaults to `flagsmith-api`.
  * `OTEL_TRACING_EXCLUDED_URL_PATHS`: Comma-separated URL paths to exclude from OTel tracing (e.g. `health/liveness,health/readiness`).


## Frontend Environment Variables[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#frontend-environment-variables "Direct link to Frontend Environment Variables")
  * `FLAGSMITH_API_URL`: The API to hit for requests. E.g. `https://edge.api.flagsmith.com/api/v1/`
  * `FLAGSMITH_ON_FLAGSMITH_API_KEY`: The Flagsmith environment key we use to manage features - [Flagsmith runs on Flagsmith](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/running-flagsmith-on-flagsmith).
  * `FLAGSMITH_ON_FLAGSMITH_API_URL`: The API URL which the Flagsmith client should communicate with. Flagsmith runs on Flagsmith. E.g. `https://edge.api.flagsmith.com/api/v1/`. If you are self-hosting and using your own Flagsmith instance to manage its own features, you would generally point this to the same domain name as your own Flagsmith instance.
  * `DISABLE_ANALYTICS_FEATURES`: Disables any in-app analytics-related features: API Usage charts, flag analytics. E.g. `DISABLE_ANALYTICS_FEATURES=1`.
  * `ENABLE_FLAG_EVALUATION_ANALYTICS`: Determines if the Flagsmith SDK should send usage analytics. If you want to enable Flag Analytics, set this. E.g. `ENABLE_FLAG_EVALUATION_ANALYTICS=1`.
  * `PROXY_API_URL`: Proxies the API via this application. Set this to the hostname of the API being proxied. Proxies `/api/v1/` through to `PROXY_API_URL`. If you are using this, any setting to `FLAGSMITH_API_URL` will be ignored and the browser will use the frontend node server to send API requests. Do not prepend `api/v1/` - it will be added automatically.
  * `GOOGLE_ANALYTICS_API_KEY`: Google Analytics key to track API usage.
  * `PYLON_APP_ID`: Pylon in-app chat widget App ID.
  * `FIRST_PROMOTER_ID`: First Promoter ID for checkout affiliates.
  * `ALLOW_SIGNUPS`: **DEPRECATED** in favour of `PREVENT_SIGNUP` in the API. Determines whether to prevent manual signups without invites. Set it to any value to allow signups.
  * `PREVENT_FORGOT_PASSWORD`: Determines whether to prevent forgot password functionality, useful for LDAP/SAML. Set it to any value to prevent forgot password functionality.
  * `PREVENT_EMAIL_PASSWORD`: Disables email address signup, login and change email functionality.
  * `ENABLE_MAINTENANCE_MODE`: Puts the site into maintenance mode. Set it to any value to enable maintenance.
  * `AMPLITUDE_API_KEY`: The Amplitude key to use for behaviour tracking.
  * `REO_API_KEY`: The Reo key to use for behaviour tracking.
  * `MIXPANEL_API_KEY`: Mixpanel analytics key to use for behaviour tracking.
  * `SENTRY_API_KEY`: Sentry key for error reporting.
  * `ALBACROSS_CLIENT_ID`: Albacross client ID key for behaviour tracking.
  * `BASE_URL`: Used for specifying a base URL path that's ignored during routing if serving from a subdirectory.
  * `USE_SECURE_COOKIES`: Enable/disable the use of secure cookies. If deploying the frontend in a private network without a domain/SSL cert, disable secure cookies to ensure that session token is persisted. Default: true.
  * `COOKIE_SAME_SITE`: Define the value of the SameSite attribute for the session token cookie set by the frontend. Further reading on this value is available [here](https://web.dev/articles/samesite-cookies-explained). Default: 'none'.


## OAuth configuration[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-configuration "Direct link to OAuth configuration")
### Google OAuth[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-google "Direct link to Google OAuth")
To configure Google OAuth, ensure you have set the relevant OAuth client credentials in your deployment platform, and created the **Flagsmith on Flagsmith** flag as described in the [OAuth guide](https://docs.flagsmith.com/administration-and-security/access-control/oauth). This flag controls whether Google SSO is available in your instance.
### GitHub OAuth[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-github "Direct link to GitHub OAuth")
To configure GitHub OAuth, ensure you have set `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` in your environment, and created the **Flagsmith on Flagsmith** flag as described in the [OAuth guide](https://docs.flagsmith.com/administration-and-security/access-control/oauth). This enables the GitHub SSO option in your instance.
[Previous Initial Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup)[Next Email Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/email-setup)
  * [API Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#api-environment-variables)
  * [Frontend Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#frontend-environment-variables)
  * [OAuth configuration](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-configuration)
    * [Google OAuth](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-google)
    * [GitHub OAuth](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#oauth-github)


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