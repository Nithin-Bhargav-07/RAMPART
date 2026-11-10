<!-- Source: https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts/ -->

[Skip to main content](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#__docusaurus_skipToContent_fallback)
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
  * Targeting & Rollouts


On this page
# Targeting and Rollouts: Concepts & Overview
Flagsmith provides powerful targeting and rollout capabilities to help you deliver features safely, progressively, and with maximum control. This page explains the concepts and available operations for targeting and rollouts.
## What is Targeting?[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#what-is-targeting "Direct link to What is Targeting?")
**Targeting** is the practice of controlling feature flag states for specific users or groups, rather than for all users at once. This enables you to:
  * Release features to internal users, beta testers, or select customers before a full launch.
  * Target features to users with specific traits (such as geography, subscription level, device type, or application version).
  * Run experiments (A/B or multivariate tests) by segmenting your user base.
  * Roll out features gradually to reduce risk and monitor impact.


## What is a Rollout?[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#what-is-a-rollout "Direct link to What is a Rollout?")
A **rollout** is a staged release of a feature to a subset of users, often increasing the percentage of users over time. Rollouts help you to:
  * Minimise the impact of bugs or regressions by limiting exposure.
  * Monitor performance and user feedback before a full launch.
  * Quickly disable ("kill switch") a feature for affected users if issues arise.


## Targeting and Rollout Operations in Flagsmith[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#targeting-and-rollout-operations-in-flagsmith "Direct link to Targeting and Rollout Operations in Flagsmith")
Flagsmith supports several operations for targeting and rollouts.
### Environment-level Flags[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#environment-level-flags "Direct link to Environment-level Flags")
  * Control a feature for all users in a given environment (e.g., development, staging, production).
  * Useful for broad control and environment-specific testing.


### Identity Targeting[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#identity-targeting "Direct link to Identity Targeting")
  * Override feature flags for individual users ("identities").
  * Enables internal testing, QA, customer support, or personalised experiences at the user level.


### Segment Targeting[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#segment-targeting "Direct link to Segment Targeting")
  * Define **segments** —groups of users matching rules based on traits (e.g., location, plan, app version, usage).
  * Override feature flags for all users in a segment.
  * Segments can be combined with percentage rollouts and other rules for advanced targeting.


### Staged Rollouts[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#staged-rollouts "Direct link to Staged Rollouts")
  * Gradually enable a feature for a percentage of users, either globally or within a segment.
  * Useful for canary releases, progressive delivery, and experimentation.
  * Flagsmith uses a deterministic hashing algorithm to ensure consistent user experiences during rollouts.


### Multivariate Flags[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#multivariate-flags "Direct link to Multivariate Flags")
  * Assign users to different flag "variants" (e.g., for A/B/n testing) based on defined weightings.
  * Can be combined with targeting and rollouts for advanced experiments and optimisation.


## Why Use Targeting and Rollouts?[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#why-use-targeting-and-rollouts "Direct link to Why Use Targeting and Rollouts?")
  * **Reduce risk:** Catch issues early by exposing new features to a small group first.
  * **Personalise experiences:** Deliver features to users who will benefit most.
  * **Experiment and optimise:** Test multiple variants and measure impact.
  * **Comply with requirements:** Target features to specific regions, plans, or device types.
  * **Respond quickly:** Instantly disable features for affected users if problems arise.


## Learn More[​](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#learn-more "Direct link to Learn More")
  * [Managing Identities](https://docs.flagsmith.com/flagsmith-concepts/identities)
  * [Segments & Segment Targeting](https://docs.flagsmith.com/flagsmith-concepts/segments)
  * [Staged Feature Rollouts](https://docs.flagsmith.com/managing-flags/rollout/rollout-by-percentage)
  * [A/B and Multivariate Testing](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Managing Features & Multivariate Flags](https://docs.flagsmith.com/managing-flags/core-management)


[Previous Platform Architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture)[Next Identities](https://docs.flagsmith.com/flagsmith-concepts/identities)
  * [What is Targeting?](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#what-is-targeting)
  * [What is a Rollout?](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#what-is-a-rollout)
  * [Targeting and Rollout Operations in Flagsmith](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#targeting-and-rollout-operations-in-flagsmith)
    * [Environment-level Flags](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#environment-level-flags)
    * [Identity Targeting](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#identity-targeting)
    * [Segment Targeting](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#segment-targeting)
    * [Staged Rollouts](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#staged-rollouts)
    * [Multivariate Flags](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#multivariate-flags)
  * [Why Use Targeting and Rollouts?](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#why-use-targeting-and-rollouts)
  * [Learn More](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts#learn-more)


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