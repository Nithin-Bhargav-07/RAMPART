<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication#__docusaurus_skipToContent_fallback)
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
        * [Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication)
        * [Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
      * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
  * [Flags API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/)
  * Authentication


On this page
# Authentication
The Flags API uses a non-secret **Environment Key** for authentication. This key is safe to be exposed in public, client-side applications. See [Integration Approaches](https://docs.flagsmith.com/best-practices/integration-approaches#client-side-sdk-flag-endpoints-are-public) for security best practices when using client-side keys.
## Finding Your Environment Key[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication#finding-your-environment-key "Direct link to Finding Your Environment Key")
You can find the Environment Key for each of your environments in the Flagsmith dashboard.
  1. Navigate to the project you want to work with.
  2. Go to the **Environments** tab.
  3. You will see a list of your environments, each with its own Client-side Environment Key.


## Using the Environment Key[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication#using-the-environment-key "Direct link to Using the Environment Key")
You must supply the Environment Key with each request in an HTTP header named `X-Environment-Key`.

```


X-Environment-Key: <Your client-side SDK key>  



```

The SDKs handle this for you automatically when you initialize them with the key. If you are making direct calls to the API, you will need to include this header in every request.
[Previous Flags API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/)[Next Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Finding Your Environment Key](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication#finding-your-environment-key)
  * [Using the Environment Key](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication#using-the-environment-key)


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