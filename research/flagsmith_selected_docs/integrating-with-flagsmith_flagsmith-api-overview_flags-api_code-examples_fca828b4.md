<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search`⌘``K`
  * [Getting Started](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Flagsmith Concepts](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Managing Flags](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * [Best Practices](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Performance](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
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
  * [Project & Community](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
  * [Flags API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/)
  * Code Examples


On this page
# Code Examples
Here are some `curl` examples demonstrating how to interact directly with the Flags API. See [Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication) for details on how to obtain and use your Environment Key.
### Get Environment Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples#get-environment-flags "Direct link to Get Environment Flags")
This command retrieves all the default flag states and remote config values for a specific environment.

```


curl 'https://edge.api.flagsmith.com/api/v1/flags/' \  





    -H 'X-Environment-Key: <Your client-side SDK key>'  



```

### Get Flags for an Identified User[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples#get-flags-for-an-identified-user "Direct link to Get Flags for an Identified User")
This command performs the entire SDK identity workflow in a single call:
  1. Lazily creates an identity if it doesn't already exist.
  2. Sets or updates traits for that identity.
  3. Receives the flags for that identity, including any segment or identity-specific overrides.



```


curl --request POST 'https://edge.api.flagsmith.com/api/v1/identities/' \  





    --header 'X-Environment-Key: <Your client-side SDK key>' \  





    --header 'Content-Type: application/json' \  





    --data-raw '{  





        "identifier":"user_12345",  





        "traits": [  





            {  





                "trait_key": "subscription_plan",  





                "trait_value": "premium"  





            },  





            {  





                "trait_key": "has_beta_access",  





                "trait_value": true  





            }  





        ]  





    }'  



```

[Previous Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/authentication)[Next Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
  * [Get Environment Flags](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples#get-environment-flags)
  * [Get Flags for an Identified User](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/flags-api/code-examples#get-flags-for-an-identified-user)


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