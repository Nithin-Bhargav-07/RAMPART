<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#__docusaurus_skipToContent_fallback)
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
      * [Docker](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker)
      * [Kubernetes and OpenShift](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/kubernetes-openshift)
      * [Cloud Providers](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/cloud-providers/aws)
      * [One-Click Installers](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/one-click-installers)
      * [Manual Installation](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/manual-installation)
    * [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy)
    * [Core Configuration](https://docs.flagsmith.com/category/core-configuration)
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
  * Hosting Guides
  * Docker


On this page
# Docker
This guide explains how to run a full Flagsmith environment on your local machine using Docker. This is useful for development, testing, or evaluating Flagsmith's features.
You can use Docker to set up an entire [Flagsmith Feature Flag](https://www.flagsmith.com) environment locally:

```


curl -o docker-compose.yml https://raw.githubusercontent.com/Flagsmith/flagsmith/main/docker-compose.yml  





docker-compose -f docker-compose.yml up  



```

Wait for the images to download and run, then visit <http://localhost:8000>. On a fresh install, the dashboard shows a **Welcome to Flagsmith** screen: select **Get Started** to create your admin account and your first organisation. Nothing is printed to the Compose logs for this step.
This first account is a superuser. Once it exists, the dashboard shows the usual login and sign-up pages.
## Environment Variables[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#environment-variables "Direct link to Environment Variables")
As well as the Environment Variables specified in the [API](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#api-environment-variables) and [Frontend](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables#frontend-environment-variables), you can also specify the following:
  * `GUNICORN_CMD_ARGS`: Gunicorn command line arguments. Overrides Flagsmith's defaults. See [Gunicorn documentation](https://docs.gunicorn.org/en/stable/settings.html) for reference.
  * `GUNICORN_WORKERS`: The number of [Gunicorn Workers](https://docs.gunicorn.org/en/stable/settings.html#workers) that are created
  * `GUNICORN_THREADS`: The number of [Gunicorn Threads per Worker](https://docs.gunicorn.org/en/stable/settings.html#threads)
  * `GUNICORN_TIMEOUT`: The number of seconds before the [Gunicorn times out](https://docs.gunicorn.org/en/stable/settings.html#timeout)
  * `ACCESS_LOG_FORMAT`: Message format for Gunicorn's access log. See [variable details](https://docs.gunicorn.org/en/stable/settings.html#access-log-format) to define your own format.
  * `ACCESS_LOG_LOCATION`: The location to write access logs to. If set to `-`, the logs will be sent to `stdout`


## Platform Architectures[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#platform-architectures "Direct link to Platform Architectures")
Our Docker images are built against the following CPU architectures:
  * `amd64`
  * `linux/arm64`
  * `linux/arm/v7`


## Image Format[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#image-format "Direct link to Image Format")
From version `v2.288.0`, we publish our images with [OCI](https://opencontainers.org/) media types instead of Docker v2 media types. Earlier tags do not change.
Current versions of Docker, containerd and Kubernetes pull OCI images. Some older tools do not. This includes old Docker Engine versions, and private registries or pull-through mirrors that only accept Docker v2 manifests. If you pull or mirror our images through one of these, upgrade it before you upgrade Flagsmith.
To see the media type of a tag, run:

```


docker buildx imagetools inspect flagsmith/flagsmith:<tag>  



```

## Architecture[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#architecture "Direct link to Architecture")
The docker-compose file runs the following containers:
### Frontend Dashboard and REST API Combined - Port 8000[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#frontend-dashboard-and-rest-api-combined---port-8000 "Direct link to Frontend Dashboard and REST API Combined - Port 8000")
The web user interface allows you to create accounts and manage your flags. The frontend is written in Node.js and React.
The web user interface communicates via REST to the API that powers the application. The SDK clients also connect to this API. The API is written in Django and the Django REST Framework.
Once you have created an account and some flags, you can then start using the API with one of the [Flagsmith Client SDKs](https://github.com/Flagsmith?q=client&type=&language=). You will need to override the API endpoint for each SDK to point to <http://localhost:8000/api/v1/>.
You can access the Django Admin console to get CRUD access to some of the core tables within the API. The admin account you created on first run is a superuser. To log in with its email and password, set `ENABLE_ADMIN_ACCESS_USER_PASS: 'true'` in the API's environment and restart; see [Using the Django Admin](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/using-the-django-admin#authentication). To create another superuser, run:

```


docker compose exec flagsmith flagsmith createsuperuser  



```

You can then access the admin dashboard at <http://localhost:8000/admin/>
### PostgreSQL Database[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#postgresql-database "Direct link to PostgreSQL Database")
The REST API stores all its data within a PostgreSQL database. Schema changes will be carried out automatically when upgrading using Django Migrations.
### Experimentation[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#experimentation "Direct link to Experimentation")
To try out [experimentation](https://docs.flagsmith.com/experimentation/connect-a-warehouse), choose **Flagsmith database** in **Environment Settings > Warehouse**. The API then receives SDK events at `http://localhost:8000/api/v1/events/` and stores them in its PostgreSQL database.
The Flagsmith database is only meant for trying out experimentation. For production, connect a dedicated warehouse such as ClickHouse or Databricks.
## Access Flagsmith Remotely[​](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#access-flagsmith-remotely "Direct link to Access Flagsmith Remotely")
You will need to either open ports into your Docker host or set up a reverse proxy to access the two Flagsmith services (dashboard and API). You will also need to configure the dashboard environment variable `API_URL`, which tells the dashboard where the REST API is located.
[Previous Deployment and Self-hosting Overview](https://docs.flagsmith.com/deployment-self-hosting/)[Next Kubernetes and OpenShift](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/kubernetes-openshift)
  * [Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#environment-variables)
  * [Platform Architectures](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#platform-architectures)
  * [Image Format](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#image-format)
  * [Architecture](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#architecture)
    * [Frontend Dashboard and REST API Combined - Port 8000](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#frontend-dashboard-and-rest-api-combined---port-8000)
    * [PostgreSQL Database](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#postgresql-database)
    * [Experimentation](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#experimentation)
  * [Access Flagsmith Remotely](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#access-flagsmith-remotely)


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