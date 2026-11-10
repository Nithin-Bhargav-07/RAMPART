<!-- Source: https://docs.flagsmith.com/sdk-api/sdk-v-1-flags -->

[Skip to main content](https://docs.flagsmith.com/sdk-api/sdk-v-1-flags#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Flagsmith SDK API](https://docs.flagsmith.com/sdk-api)
    * [Introduction](https://docs.flagsmith.com/sdk-api/flagsmith-api)
    * [sdk](https://docs.flagsmith.com/sdk-api/sdk)
      * [sdk_v1_environment_document](https://docs.flagsmith.com/sdk-api/sdk-v-1-environment-document)
      * [sdk_v1_flags](https://docs.flagsmith.com/sdk-api/sdk-v-1-flags)
      * [sdk_v1_get_identities](https://docs.flagsmith.com/sdk-api/sdk-v-1-get-identities)
      * [sdk_v1_post_identities](https://docs.flagsmith.com/sdk-api/sdk-v-1-post-identities)


  * [](https://docs.flagsmith.com/)
  * [Flagsmith SDK API](https://docs.flagsmith.com/sdk-api)
  * [sdk](https://docs.flagsmith.com/sdk-api/sdk)
  * sdk_v1_flags


# sdk_v1_flags

```
GET 
## /api/v1/flags/

```

Retrieve the feature flags for an environment.
* * *
_Note_ : when providing the `feature` query argument, this endpoint will return either a single object or a 404 (if the feature does not exist) rather than a list.
* * *
_Note_ : using this endpoint with an identifier is deprecated. Please use `/api/v1/identities/?identifier=<identifier>` instead.
## Request[​](https://docs.flagsmith.com/sdk-api/sdk-v-1-flags#request "Direct link to Request")
## Responses[​](https://docs.flagsmith.com/sdk-api/sdk-v-1-flags#responses "Direct link to Responses")
  * 200


[Previous sdk_v1_environment_document](https://docs.flagsmith.com/sdk-api/sdk-v-1-environment-document)[Next sdk_v1_get_identities](https://docs.flagsmith.com/sdk-api/sdk-v-1-get-identities)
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