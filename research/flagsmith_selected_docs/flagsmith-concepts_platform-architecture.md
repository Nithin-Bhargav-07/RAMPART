<!-- Source: https://docs.flagsmith.com/flagsmith-concepts/platform-architecture -->

[Skip to main content](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#__docusaurus_skipToContent_fallback)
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
  * Platform Architecture


On this page
# Flagsmith Platform Architecture
Flagsmith architecture supports a range of deployment models to suit different organisational needs, from fully managed SaaS to self-hosted and on-premises solutions.
## Conceptual Overview[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#conceptual-overview "Direct link to Conceptual Overview")
The most important components in Flagsmith's architecture are:
  * **Frontend dashboard** : A web interface for managing projects, environments, feature flags, and user permissions. This is where most configuration and management tasks are performed.
  * **Core API** : RESTful API that powers the dashboard and SDKs. These endpoints are used for automation, integrations, and direct management of Flagsmith resources.
  * **Edge API** : A globally distributed API for low-latency flag evaluation, especially useful for applications with users around the world.
  * **SDKs** : Client libraries (available for many languages and platforms) that connect your applications and services to Flagsmith, enabling real-time feature flag evaluation and remote configuration.
  * **Integrations** : Optional connectors to third-party tools and services (e.g., analytics, notifications, monitoring). These can be configured via the dashboard or API.
  * **Database** : Stores all persistent data, such as organisations, projects, features, and audit logs. Managed by Flagsmith in SaaS, but by your team in self-hosted/on-prem deployments.
  * **Ingestion server** : A web service that receives events from SDKs (e.g. for [experimentation](https://docs.flagsmith.com/experimentation)) and writes them to Kafka.
  * **Kafka** : Message bus used to reliably deliver events to the warehouse.
  * **Warehouse delivery** : Inserts events into each environment's warehouse, retries failed inserts, and records delivery status.
  * **Warehouse** : Analytical database that stores events and runs the aggregations the Core API requests.


The architecture is REST-based, with both SDK clients and the dashboard interacting with the Core API. The platform is designed to be cloud-native, supporting containerisation and orchestration for scalability and reliability.
## Deployment Models[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#deployment-models "Direct link to Deployment Models")
Flagsmith can be deployed in three main ways, each with conceptual differences in management, control, and responsibility. The following diagrams illustrate the architecture for each model:
### 1. SaaS (Cloud-Hosted)[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#1-saas-cloud-hosted "Direct link to 1. SaaS \(Cloud-Hosted\)")
  * **Managed by Flagsmith** : No infrastructure to manage; get started instantly.
  * **Automatic scaling, security, and updates** : All handled by the Flagsmith team.
  * **Global Edge API** : Provides low-latency flag delivery worldwide.
  * **Best for** : Teams who wish to focus on product development and avoid infrastructure overhead.


![SaaS Architecture](https://docs.flagsmith.com/assets/images/saas-architecture-a398a405afcb5b84ad9192b75023bc21.svg)
_The diagram above shows the SaaS deployment model, where all infrastructure is managed by Flagsmith and the Edge API ensures global low-latency delivery._
#### Experimentation on SaaS[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#experimentation-on-saas "Direct link to Experimentation on SaaS")
Flagsmith runs the whole experimentation pipeline. Events go to the Flagsmith-managed ClickHouse warehouse directly from Kafka, or to your own warehouse through warehouse delivery.
![SaaS Experimentation Architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture)
_The diagram above shows how experiment events flow on SaaS, to the managed warehouse or to your own._
### 2. Self-Hosted (Cloud or Private Cloud)[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#2-self-hosted-cloud-or-private-cloud "Direct link to 2. Self-Hosted \(Cloud or Private Cloud\)")
  * **Managed by your team** : Deploy Flagsmith on your own cloud infrastructure (e.g., AWS, GCP, Azure, DigitalOcean) using Docker, Kubernetes, or other orchestration tools.
  * **Full control** : You manage scaling, security, updates, and integrations.
  * **Customisation** : Integrate with your own authentication, analytics, and infrastructure.
  * **Best for** : Teams with specific compliance, data residency, or custom integration requirements.


### 3. On-Premises (Enterprise Edition)[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#3-on-premises-enterprise-edition "Direct link to 3. On-Premises \(Enterprise Edition\)")
  * **Deployed in your private data centre or isolated cloud** : For maximum control and data sovereignty.
  * **Enterprise features** : Advanced authentication (Okta, LDAP, SAML, ADFS), custom fields, support for additional databases (Oracle, MySQL), and more.
  * **Orchestration support** : Kubernetes, OpenShift, AWS ECS, GCP AppEngine, Azure Container Instances, and more.
  * **Best for** : Organisations with strict regulatory, security, or data sovereignty requirements.


![Self-Hosted / On-Prem Architecture](https://docs.flagsmith.com/assets/images/architecture-2a88f16de188575728625ff638a36ccd.svg)
_The diagram above illustrates the Self-Hosted and On-Premises deployment models, where your team manages the infrastructure and has full control over security, compliance, and integrations._
#### Experimentation on Self-Hosted and On-Premises[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#experimentation-on-self-hosted-and-on-premises "Direct link to Experimentation on Self-Hosted and On-Premises")
Your team runs the ingestion server, Kafka and warehouse delivery alongside the Core API. Events go to your own warehouse through warehouse delivery. See [Connect a Warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse) for supported warehouses.
![Self-Hosted Experimentation Architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture)
_The diagram above shows how experiment events flow on Self-Hosted and On-Premises deployments, where every component, including the warehouse, is run by your team._
## What's next[​](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#whats-next "Direct link to What's next")
  * [Deployment Options](https://docs.flagsmith.com/deployment-self-hosting)
  * [Version Comparison](https://flagsmith.com/pricing)
  * [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)


[Previous Data Model](https://docs.flagsmith.com/flagsmith-concepts/data-model)[Next Targeting & Rollouts](https://docs.flagsmith.com/flagsmith-concepts/targeting-and-rollouts/)
  * [Conceptual Overview](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#conceptual-overview)
  * [Deployment Models](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#deployment-models)
    * [1. SaaS (Cloud-Hosted)](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#1-saas-cloud-hosted)
    * [2. Self-Hosted (Cloud or Private Cloud)](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#2-self-hosted-cloud-or-private-cloud)
    * [3. On-Premises (Enterprise Edition)](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#3-on-premises-enterprise-edition)
  * [What's next](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture#whats-next)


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