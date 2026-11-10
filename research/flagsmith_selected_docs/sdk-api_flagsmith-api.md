<!-- Source: https://docs.flagsmith.com/sdk-api/flagsmith-api -->

[Skip to main content](https://docs.flagsmith.com/sdk-api/flagsmith-api#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Flagsmith SDK API](https://docs.flagsmith.com/sdk-api)
    * [Introduction](https://docs.flagsmith.com/sdk-api/flagsmith-api)
    * [sdk](https://docs.flagsmith.com/sdk-api/sdk)


  * [](https://docs.flagsmith.com/)
  * [Flagsmith SDK API](https://docs.flagsmith.com/sdk-api)
  * Introduction


On this page
# Flagsmith SDK API
The SDK API is designed to be used by Flagsmith SDKs to evaluate feature flags and retrieve environment data.
## Authentication[​](https://docs.flagsmith.com/sdk-api/flagsmith-api#authentication "Direct link to Authentication")
The SDK API is designed to be publicly accessible. Calls need to have an environment key supplied with each request. This is provided as an HTTP header, with the name `X-Environment-Key` and the value of the Environment Key that you can find within the Flagsmith administrative area. See [Flags API Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication) for more details.
## Core API[​](https://docs.flagsmith.com/sdk-api/flagsmith-api#core-api "Direct link to Core API")
Please note that the SDK API is specifically to be used with our [SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview). If you want to drive aspects of Flagsmith programmatically, you need to use our private [Core API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api).
You can find the full spec to our Core API [here](https://api.flagsmith.com/api/v1/docs/).
[Previous Flagsmith SDK API](https://docs.flagsmith.com/sdk-api)[Next sdk](https://docs.flagsmith.com/sdk-api/sdk)
  * [Authentication](https://docs.flagsmith.com/sdk-api/flagsmith-api#authentication)
  * [Core API](https://docs.flagsmith.com/sdk-api/flagsmith-api#core-api)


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