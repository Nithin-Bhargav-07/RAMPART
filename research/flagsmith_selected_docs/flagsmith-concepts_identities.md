<!-- Source: https://docs.flagsmith.com/flagsmith-concepts/identities -->

[Skip to main content](https://docs.flagsmith.com/flagsmith-concepts/identities#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Getting Started](https://docs.flagsmith.com/getting-started/feature-flags)
  * [Flagsmith Concepts](https://docs.flagsmith.com/flagsmith-concepts/data-model)
    * [Data Model](https://docs.flagsmith.com/flagsmith-concepts/data-model)
    * [Platform Architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture)
    * [Targeting & Rollouts](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts/)
    * [Identities](https://docs.flagsmith.com/flagsmith-concepts/identities)
    * [Segments](https://docs.flagsmith.com/flagsmith-concepts/segments/)
  * [Managing Flags](https://docs.flagsmith.com/managing-flags/core-management)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * [Best Practices](https://docs.flagsmith.com/best-practices/flag-lifecycle)
  * [Performance](https://docs.flagsmith.com/performance/edge-proxy)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Flagsmith Concepts
  * Identities


On this page
# Identities
Feature flags are great, but they can be a very blunt tool, only allowing you to enable or disable flags across your entire user base. In order to target users more precisely, and to be able to perform [staged feature roll-outs](https://docs.flagsmith.com/managing-flags/rollout/rollout-by-percentage) or [A/B and multivariate tests](https://docs.flagsmith.com/experimentation-ab-testing), you need to _identify your users_.
Identities are created within Flagsmith automatically the first time they are identified from your client SDKs. Generally, you would make a call to identify a user with a unique string or identifier whenever they log into your application or site. The SDK will then send an API message to the Flagsmith API, with the relevant identity information.
tip
The SDK part of the Flagsmith API is public by design; the environment key is intended to be public. When identifying users, it is important to use an identity value that is not easy to guess. For example, if you used an incrementing integer to identify your users, it would be trivial to request identities by enumerating this integer. This would effectively provide public access to any user traits that are associated with users.
We strongly recommend using an unguessable, unidentifiable identity key, such as a [GUID](https://en.wikipedia.org/wiki/Universally_unique_identifier), when identifying your users, to prevent unintentionally leaking identity trait data.
## Identity Overrides[​](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-overrides "Direct link to Identity Overrides")
Once you have uniquely identified a user, you can then override features for that user from your environment defaults. For example, you've pushed a feature into production, but the relevant feature flag is still hiding that feature from all of your users. You can now override that flag for your own user, and test that feature. Once you are happy with everything, you can roll that feature out to all of your users by enabling the flag itself.
Identities are specific and individual for each environment within your project. For example, joe@yourwebsite.com would be a different identity in your development environment to the one in production, and they can have different features enabled for each environment.
## Identity Feature Flags[​](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-feature-flags "Direct link to Identity Feature Flags")
By default, identities receive the default flags for their environment. The main use-case for identities is to be able to override flags and configs on a per-identity basis. You can do this by navigating to the users page, finding the user and modifying their flags.
## Identity Traits[​](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-traits "Direct link to Identity Traits")
You can also use Flagsmith to store 'traits' against identities. traits are key/value pairs that are associated with individual identities for a particular environment. traits have two purposes outlined below, but the main use case is to drive [segments](https://docs.flagsmith.com/flagsmith-concepts/segments).
important
The maximum size of each individual trait value is **_2000 bytes_**. You cannot store more data than that in a single trait, and the API will return a 500 error if you try to do so.
### Using Traits to Drive Segments[​](https://docs.flagsmith.com/flagsmith-concepts/identities#using-traits-to-drive-segments "Direct link to Using Traits to Drive Segments")
Let's say you are working on a mobile app, and you want to control a feature based on the version of the application that the identity is using. When you integrate the Flagsmith SDK, you would pass the application version number to the Flagsmith platform as a trait key/value pair:

```


const identifier = "user_512356";  





const traits = {  





  app_version: YourApplication.getVersion()  





}  





  





const flags = flagsmith.getIdentityFlags(identifier, traits);  



```

Here we are setting the trait key `app_version` with the value of `YourApplication.getVersion()`.You can now create a [segment](https://docs.flagsmith.com/flagsmith-concepts/segments) that is based on the application version and manage features based on the application version.
Traits are completely free-form. You can store any number of traits, with any relevant information you see fit, in the platform and then use segments to control features based on these trait values.
## Identity and Trait Storage[​](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-and-trait-storage "Direct link to Identity and Trait Storage")
Identities are persisted within the Flagsmith platform, along with any traits that have been assigned to them. When flags are evaluated for an identity, the full complement of traits stored within the platform are used, even if they were not all sent as part of the request.
This can be useful if, at runtime, your application does not have all the relevant trait data available for that particular identity; any traits provided will be combined with the traits stored within Flagsmith before the evaluation engine runs.
There are some [exceptions to this rule](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side) with Server-side SDKs running in local evaluation mode.
info
Note that, when using our SaaS platform, there might be a short delay from the initial request to write or update traits for an identity and them being used in subsequent evaluations.
### Using Traits as a Data-store[​](https://docs.flagsmith.com/flagsmith-concepts/identities#using-traits-as-a-data-store "Direct link to Using Traits as a Data-store")
Traits can also be used to store additional data about your users that would be cumbersome to store within your application. Some possible uses for traits could be:
  * Storing whether the user has accepted a new set of terms and conditions.
  * Storing the last viewed page of the application so that you can resume the users place later, across any device.


Generally if they are lower-value pieces of information about your user, it might be simpler/easier to store them in Flagsmith rather than in your core application.
Traits are stored natively as either numbers, strings or booleans.
## Traits Powering Segments[​](https://docs.flagsmith.com/flagsmith-concepts/identities#traits-powering-segments "Direct link to Traits Powering Segments")
Traits can be used within your application, but they can also be used to power [segments](https://docs.flagsmith.com/flagsmith-concepts/segments).
## Trait Value Data Types[​](https://docs.flagsmith.com/flagsmith-concepts/identities#trait-value-data-types "Direct link to Trait Value Data Types")
tip
You can remove a trait by sending `null` as the trait value.
Trait values can be stored as one of four different data types:
  * Boolean.
  * String (max length 2000 bytes).
  * Int (32 bit signed).
  * Float (typically has a range of around 1E-307 to 1E+308 with a precision of at least 15 digits).


If you need to store 64 bit integers or very high precision floats we suggest storing them as strings and then doing the type conversion within the SDK.
## Transient Traits and Identities[​](https://docs.flagsmith.com/flagsmith-concepts/identities#transient-traits "Direct link to Transient Traits and Identities")
In some privacy-sensitive cases, you may want to evaluate flags based on traits without persisting those traits in Flagsmith long term. Transient traits and identities let you send data for evaluation while avoiding long-lived storage in the platform. See your SDK documentation for how to mark traits or identities as transient when evaluating flags.
For more information, see:
  * [Managing identities](https://docs.flagsmith.com/flagsmith-concepts/identities).


[Previous Targeting & Rollouts](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts/)[Next Segments](https://docs.flagsmith.com/flagsmith-concepts/segments/)
  * [Identity Overrides](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-overrides)
  * [Identity Feature Flags](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-feature-flags)
  * [Identity Traits](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-traits)
    * [Using Traits to Drive Segments](https://docs.flagsmith.com/flagsmith-concepts/identities#using-traits-to-drive-segments)
  * [Identity and Trait Storage](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-and-trait-storage)
    * [Using Traits as a Data-store](https://docs.flagsmith.com/flagsmith-concepts/identities#using-traits-as-a-data-store)
  * [Traits Powering Segments](https://docs.flagsmith.com/flagsmith-concepts/identities#traits-powering-segments)
  * [Trait Value Data Types](https://docs.flagsmith.com/flagsmith-concepts/identities#trait-value-data-types)
  * [Transient Traits and Identities](https://docs.flagsmith.com/flagsmith-concepts/identities#transient-traits)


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