<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#__docusaurus_skipToContent_fallback)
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
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * Integration Overview


On this page
# Integration Overview
Flagsmith is designed to be integrated into your applications in a variety of ways, depending on your architecture and requirements. This guide provides an overview of the different integration options available.
## Deciding between Front-end and Back-end Feature Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#deciding-between-front-end-and-back-end-feature-flags "Direct link to Deciding between Front-end and Back-end Feature Flags")
One of the first decisions to make when integrating Flagsmith is whether to evaluate flags on the front-end (client-side) or back-end (server-side).
### Front-end / Client-side[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#front-end--client-side "Direct link to Front-end / Client-side")
Client-side SDKs (for browsers, mobile apps, etc.) are great for features that directly impact the user interface, such as showing or hiding a new element, changing button colours, or running A/B tests on UI components.
  * **Pros:** Fast UI updates, easy to implement for UI-related features.
  * **Cons:** The Environment Key is public, and segment/targeting rules are not exposed to the client to prevent leaking sensitive information.


### Back-end / Server-side[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#back-end--server-side "Direct link to Back-end / Server-side")
Server-side SDKs run in your trusted back-end environment. They are ideal for controlling deeper application logic, such as enabling a new API endpoint, changing the behaviour of an algorithm, or managing access to certain features based on user permissions that are only known on the server.
  * **Pros:** Secure environment, full access to all targeting rules, can be used to control critical application logic.
  * **Cons:** May require an additional API call from the front-end to the back-end to get the flag state if it's needed in the UI.


You can read more about the differences in our [SDKs Overview documentation](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview).
## Identities and Traits[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#identities-and-traits "Direct link to Identities and Traits")
To get the most out of Flagsmith, you'll want to identify your users. This allows you to:
  * Override flags for specific users.
  * Run A/B tests.
  * Gradually roll out features to a percentage of your users.
  * Target features to specific segments of users.


An **identity** represents a single user in your application. You can also store **traits** against an identity. Traits are key-value pairs that describe a user, for example, their subscription plan, their location, or how many times they've logged in.
You can learn more in our documentation on [Managing Identities](https://docs.flagsmith.com/flagsmith-concepts/identities).
### Transient Traits and Identities[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#transient-traits-and-identities "Direct link to Transient Traits and Identities")
For privacy-sensitive use cases, you can use transient traits and identities. This allows you to evaluate flags based on user data without persisting that data in Flagsmith. This is useful for things like:
  * Using PII (Personally Identifiable Information) for segmentation without storing it.
  * Running experiments on anonymous users.
  * Temporarily overriding a trait for a single session.


Learn more about this feature in our [Transient Traits and Identities documentation](https://docs.flagsmith.com/flagsmith-concepts/identities#transient-traits).
## Local Evaluation Mode[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#local-evaluation-mode "Direct link to Local Evaluation Mode")
For low-latency, high-throughput back-end use cases, you can run SDKs in Local Evaluation mode or use the [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy). In this mode the SDK periodically fetches an environment document and evaluates flags locally without making per-request calls to the Flagsmith API. See the [Server-side SDKs documentation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side#local-evaluation-mode-network-behaviour) for detailed behaviour and trade-offs.
## Third-party Integrations[​](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#third-party-integrations "Direct link to Third-party Integrations")
Flagsmith also integrates with a variety of third-party tools for analytics, project management, and more. You can browse all available integrations in the [Integrations section](https://docs.flagsmith.com/third-party-integrations/analytics/segment).
[Previous Edge API](https://docs.flagsmith.com/performance/edge-api)[Next SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/)
  * [Deciding between Front-end and Back-end Feature Flags](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#deciding-between-front-end-and-back-end-feature-flags)
    * [Front-end / Client-side](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#front-end--client-side)
    * [Back-end / Server-side](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#back-end--server-side)
  * [Identities and Traits](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#identities-and-traits)
    * [Transient Traits and Identities](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#transient-traits-and-identities)
  * [Local Evaluation Mode](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#local-evaluation-mode)
  * [Third-party Integrations](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview#third-party-integrations)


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