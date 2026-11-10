<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies#__docusaurus_skipToContent_fallback)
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
  * Caching Strategies


On this page
# Caching Strategies
The application utilises an in-memory cache for a number of different API endpoints to improve performance. The main things that are cached are listed below:
  1. Environment flags - the application utilises an in memory cache for the flags returned when calling /flags. The number of seconds this is cached for is configurable using the environment variable `"CACHE_FLAGS_SECONDS"`
  2. Project segments - the application utilises an in memory cache for returning the segments for a given project. The number of seconds this is cached for is configurable using the environment variable `"CACHE_PROJECT_SEGMENTS_SECONDS"`.
  3. Flags and identities endpoint caching - the application provides the ability to cache the responses to the GET /flags and GET /identities endpoints. The application exposes the configuration to allow the caching to be handled in a manner chosen by the developer. The configuration options are explained in more detail below.
  4. Environment document - when making heavy use of the environment document, it is often wise to utilise caching to reduce the load on the database. Details are provided below.


## Flags & Identities Endpoint Caching[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies#flags--identities-endpoint-caching "Direct link to Flags & Identities Endpoint Caching")
To enable caching on the flags and identities endpoints (GET requests only), you must set the following environment variables:  
| Environment Variable  | Description  | Example value  | Default  |  
| --- | --- | --- | --- |  
| `GET_[FLAGS|IDENTITIES]_ENDPOINT_CACHE_SECONDS`  | Number of seconds to cache the response to `GET /api/v1/flags`  | `60`  | `0`  |  
| `GET_[FLAGS|IDENTITIES]_ENDPOINT_CACHE_BACKEND`  | Python path to the django cache backend chosen. See documentation [here](https://docs.djangoproject.com/en/4.2/topics/cache/).  | `django.core.cache.backends.memcached.PyMemcacheCache`  | `django.core.cache.backends.dummy.DummyCache`  |  
| `GET_[FLAGS|IDENTITIES]_ENDPOINT_CACHE_LOCATION`  | The location for the cache. See documentation [here](https://docs.djangoproject.com/en/4.2/topics/cache/).  | `127.0.0.1:11211`  | `get_flags_endpoint_cache`  |  
An example configuration to cache both flags and identities requests for 30 seconds in a memcached instance hosted at `memcached-container`:

```


GET_FLAGS_ENDPOINT_CACHE_SECONDS: 30  





GET_FLAGS_ENDPOINT_CACHE_BACKEND: django.core.cache.backends.memcached.PyMemcacheCache  





GET_FLAGS_ENDPOINT_CACHE_LOCATION: memcached-container:11211  





GET_IDENTITIES_ENDPOINT_CACHE_SECONDS: 30  





GET_IDENTITIES_ENDPOINT_CACHE_BACKEND: django.core.cache.backends.memcached.PyMemcacheCache  





GET_IDENTITIES_ENDPOINT_CACHE_LOCATION: memcached-container:11211  



```

## Environment Document Caching[​](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies#environment-document-caching "Direct link to Environment Document Caching")
To enable caching on the environment document endpoint, you must set the following environment variables:
caution
Persistent cache should only be used with cache backends that offer a centralised cache. It should not be used with e.g. LocMemCache.
info
When using a persistent cache, a change can take a few seconds to update the cache. This can also be optimised by increasing the performance of your task processor.  
| Environment Variable  | Description  | Example value  | Default  |  
| --- | --- | --- | --- |  
| `CACHE_ENVIRONMENT_DOCUMENT_MODE`  | The caching mode. One of `PERSISTENT` or `EXPIRING`. Note that although the default is `EXPIRING` there is no caching by default due to the default value of `CACHE_ENVIRONMENT_DOCUMENT_SECONDS`  | `PERSISTENT`  | `EXPIRING`  |  
| `CACHE_ENVIRONMENT_DOCUMENT_SECONDS`  | Number of seconds to cache the environment for (only relevant when `CACHE_ENVIRONMENT_DOCUMENT_MODE=EXPIRING`)  | `60`  |  `0` ( = don't cache)  |  
[Previous Enterprise Licence](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/licence)[Next Running Flagsmith on Flagsmith](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/running-flagsmith-on-flagsmith)
  * [Flags & Identities Endpoint Caching](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies#flags--identities-endpoint-caching)
  * [Environment Document Caching](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies#environment-document-caching)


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