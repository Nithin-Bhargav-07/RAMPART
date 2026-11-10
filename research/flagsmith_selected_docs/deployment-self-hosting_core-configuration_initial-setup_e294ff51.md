<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#__docusaurus_skipToContent_fallback)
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
  * Initial Setup


On this page
# Initial Setup
A new Flagsmith instance has no users. The first account you create is a superuser: it can manage the instance and, once [password login is enabled](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/using-the-django-admin#authentication), sign in to the Django Admin at `/admin/`. Pick one of the options below, depending on your installation.
## From the dashboard (recommended)[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#from-the-dashboard-recommended "Direct link to From the dashboard \(recommended\)")
Open the dashboard, e.g. <http://localhost:8000> if you are running our [Docker Compose file](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker). While the instance has no users, the dashboard shows a **Welcome to Flagsmith** screen instead of the login page. Select **Get Started** , enter your name, email and password, then name your first organisation.
Nothing is printed to the logs for this step. Once the first account exists, the dashboard shows the usual login and sign-up pages.
## From the command line[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#from-the-command-line "Direct link to From the command line")
From a running Flagsmith container:

```


flagsmith createsuperuser  



```

For a local installation from source:

```


cd api  





python manage.py createsuperuser  



```

## Automatically on startup[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#automatically-on-startup "Direct link to Automatically on startup")
Set `ALLOW_ADMIN_INITIATION_VIA_CLI` to `true` to let the `bootstrap` command create a superuser (`ADMIN_EMAIL`), an organisation (`ORGANISATION_NAME`) and a project (`PROJECT_NAME`). Each step is skipped if a user, organisation or project already exists.
`bootstrap` runs automatically only when the container starts with `migrate-and-serve`. If you run `migrate` and `serve` as separate containers, as our Docker Compose file does, run `flagsmith bootstrap` yourself once migrations have finished. It prints a link to set the superuser's password:

```


Superuser "admin@example.com" created successfully.  





Please go to the following page and choose a password: http://localhost:8000/password-reset/confirm/.../...  



```

## Without the dashboard[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#without-the-dashboard "Direct link to Without the dashboard")
If you only run the API, you can initialise your installation by visiting `/api/v1/users/config/init/`. This page shows a basic form; submitting it creates the superuser and returns a link to set its password.  
| Parameter name  | Description  |  
| --- | --- |  
| Email  | The email address to give the installation superuser  |  
| Site name  | A human-readable name for the site, e.g. 'Flagsmith'  |  
| Site domain[1](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#user-content-fn-1)  | The domain that the frontend of the site will be running on, e.g. app.flagsmith.com. This will be used for e.g. password reset emails.  |  
## Footnotes[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#footnote-label "Direct link to Footnotes")
  1. It is important that this is correct as it is used in the password reset emails to construct the reset link. [↩](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#user-content-fnref-1)


[Previous Core Configuration](https://docs.flagsmith.com/category/core-configuration)[Next Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables)
  * [From the dashboard (recommended)](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#from-the-dashboard-recommended)
  * [From the command line](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#from-the-command-line)
  * [Automatically on startup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#automatically-on-startup)
  * [Without the dashboard](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup#without-the-dashboard)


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