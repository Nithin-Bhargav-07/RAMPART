<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples#__docusaurus_skipToContent_fallback)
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
    * [Integration Overview](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)
    * [SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/)
    * [MCP Server](https://docs.flagsmith.com/integrating-with-flagsmith/mcp-server)
    * [CLI](https://docs.flagsmith.com/integrating-with-flagsmith/CLI)
    * [OpenFeature](https://docs.flagsmith.com/integrating-with-flagsmith/openfeature)
    * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
      * [Flags API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/)
      * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
        * [Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication)
        * [Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
  * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
  * Code Examples


On this page
# Code Examples
Here is a simple example of how to use the Management API with `curl` to create a new environment within a project.

```


curl 'https://api.flagsmith.com/api/v1/environments/' \  





    -H 'Content-Type: application/json' \  





    -H 'Authorization: Api-Key <API TOKEN FROM ORGANISATION PAGE>' \  





    --data-binary '{"name":"New Environment","project":"<Project ID>"}'  



```

### Parameters[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples#parameters "Direct link to Parameters")
  * `Authorization`: Your Organisation API Token, prefixed with `Api-Key`.
  * `Content-Type`: `application/json`
  * `--data-binary`: The JSON payload containing the details of the environment you want to create. You'll need to provide the `name` for the new environment and the `project` ID it belongs to.


For more complex examples and different languages, please refer to the full code examples in the [Flags API documentation](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples).
[Previous Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication)[Next Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Parameters](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples#parameters)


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