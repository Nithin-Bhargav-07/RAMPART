<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search`⌘``K`
  * [Getting Started](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Flagsmith Concepts](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Managing Flags](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * [Best Practices](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Performance](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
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
  * [Project & Community](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
  * Management API


On this page
# Management API
The Management API allows you to programmatically manage your Flagsmith projects, environments, features, segments, and users. Essentially, any action you can perform in the Flagsmith dashboard can also be accomplished via the Management API.
This API is designed for automation, integrations, and building custom workflows on top of Flagsmith.
You do not need administrator privileges to use it. Requests act with the permissions of the API key or user making them, so any member of an organisation can use the Management API within the scope of their [permissions](https://docs.flagsmith.com/administration-and-security/access-control/rbac).
## API Explorer[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api#api-explorer "Direct link to API Explorer")
You can explore the full Management API via Swagger at <https://api.flagsmith.com/api/v1/docs/>. You can also get the OpenAPI specification in [JSON](https://api.flagsmith.com/api/v1/swagger.json) or [YAML](https://api.flagsmith.com/api/v1/swagger.yaml) format.
We also have a [Postman Collection](https://www.postman.com/flagsmith/workspace/flagsmith/overview) that you can use to experiment with the API.
info
Our Management API has a [Rate Limit](https://docs.flagsmith.com/administration-and-security/governance-and-compliance/system-limits#management-api-rate-limit) that you should be aware of.
[Previous Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)[Next Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication)
  * [API Explorer](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api#api-explorer)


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