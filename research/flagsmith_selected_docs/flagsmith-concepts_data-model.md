<!-- Source: https://docs.flagsmith.com/flagsmith-concepts/data-model -->

[Skip to main content](https://docs.flagsmith.com/flagsmith-concepts/data-model#__docusaurus_skipToContent_fallback)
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
  * Data Model


On this page
# Data Model
Flagsmith uses a flexible data model to help you manage feature flags and remote configurations across multiple projects, environments, and user groups.
Here's a high-level overview of the Flagsmith data model.
![Image](https://docs.flagsmith.com/flagsmith-concepts/data-model)
## Key Concepts[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#key-concepts "Direct link to Key Concepts")
Below you'll find a quick explanation of the main building blocks that make up the Flagsmith data model.
### Organisations[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#organisations "Direct link to Organisations")
Organisations allow you and other team members to manage projects and their features. A user can be a member of multiple organisations.
### Projects[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#projects "Direct link to Projects")
Projects contain one or more environments that share a single set of features. Organisations can have any number of projects. Paid/paying organisations can have an unlimited number of projects.
### Environments[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#environments "Direct link to Environments")
Environments are a way to separate the configuration of your features. For example, a feature might be enabled in your project's Development and Staging environments but turned off in your Production environment. A project can have any number of environments.
### Features[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#features "Direct link to Features")
Features are shared across all environments within a project, but their values/states can be modified per environment. Features can be toggled on and off or assigned values (e.g., string, integer, boolean, or multivariate values).
### Identities[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#identities "Direct link to Identities")
Identities are individual users associated with each environment. Registering identities within the client application allows you to manage features for individual users. Identity features can be overridden from your environment defaults. For example, joe@yourwebsite.com would be a different identity in your development environment to the one in production, and they can have different features enabled for each environment.
For more information, see [Identities](https://docs.flagsmith.com/flagsmith-concepts/identities).
### Traits[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#traits "Direct link to Traits")
You can store any number of traits against an identity. Traits are key-value pairs that can store any type of data. Some examples of traits that you might store against an identity include:
  * The number of times the user has logged in.
  * Whether they have accepted the application terms and conditions.
  * Their theme preference (e.g. dark mode).
  * Whether they have performed certain actions within your application.


For more information, see [Traits](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-traits).
### Segments[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#segments "Direct link to Segments")
Segments define a group of users by traits such as login count, device, location, or any number of custom-defined traits. Similar to individual users, you can override environment defaults for features for a segment. For example, you might show certain features for a "power user" segment.
For more information, see [Segments](https://docs.flagsmith.com/flagsmith-concepts/segments).
## Permissions and the data model[​](https://docs.flagsmith.com/flagsmith-concepts/data-model#permissions-and-the-data-model "Direct link to Permissions and the data model")
Permissions in Flagsmith are managed at three levels that align with the data hierarchy:
  * **Organisation** : User management, project creation
  * **Project** : Feature and segment creation/deletion, environment creation
  * **Environment** : Flag state changes, identity management, change requests


Understanding which level controls what is important when setting up access control:  
| Resource  | Defined at  | Values controlled at  | Implication for permissions  |  
| --- | --- | --- | --- |  
| Features  | Project  | Environment  | Creating/deleting a feature is project-level; changing its state is environment-level  |  
| Segments  | Project  | Project  | Segment rules are project-wide and affect all environments  |  
| Segment overrides  | Environment  | Environment  | Override values for a segment can differ per environment  |  
| Identities  | Environment  | Environment  | Each environment has its own set of identities  |  
Key insight
Features and Segments are defined at the **Project level** and shared across all Environments. This means:
  * **Creating or deleting** a feature affects all environments simultaneously
  * **Managing segments** is a project-wide capability, not per-environment
  * To control **flag values** per environment, use environment-level permissions


For detailed information on configuring access control, see [Role-based access control](https://docs.flagsmith.com/administration-and-security/access-control/rbac).
[Previous Glossary](https://docs.flagsmith.com/getting-started/glossary)[Next Platform Architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture)
  * [Key Concepts](https://docs.flagsmith.com/flagsmith-concepts/data-model#key-concepts)
    * [Organisations](https://docs.flagsmith.com/flagsmith-concepts/data-model#organisations)
    * [Projects](https://docs.flagsmith.com/flagsmith-concepts/data-model#projects)
    * [Environments](https://docs.flagsmith.com/flagsmith-concepts/data-model#environments)
    * [Features](https://docs.flagsmith.com/flagsmith-concepts/data-model#features)
    * [Identities](https://docs.flagsmith.com/flagsmith-concepts/data-model#identities)
    * [Traits](https://docs.flagsmith.com/flagsmith-concepts/data-model#traits)
    * [Segments](https://docs.flagsmith.com/flagsmith-concepts/data-model#segments)
  * [Permissions and the data model](https://docs.flagsmith.com/flagsmith-concepts/data-model#permissions-and-the-data-model)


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