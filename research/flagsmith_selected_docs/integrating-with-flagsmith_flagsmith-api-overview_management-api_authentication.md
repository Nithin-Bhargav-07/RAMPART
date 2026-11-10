<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#__docusaurus_skipToContent_fallback)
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
      * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
        * [Authentication](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication)
        * [Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Integrating with Flagsmith
  * [Flagsmith API Overview](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/)
  * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)
  * Authentication


On this page
# Authentication
To interact with the Management API, you need to authenticate your requests using an API Token associated with your Organisation, or a short-lived access token obtained through an [OIDC trust relationship](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#oidc-trust-relationships).
info
Granular permissions for your API tokens and OIDC trust relationships require an [Enterprise or Scale-Up subscription](https://flagsmith.com/pricing).
## Generating an API Token[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#generating-an-api-token "Direct link to Generating an API Token")
You can generate an API Token from the **Organisation Settings** page in the Flagsmith dashboard.
  1. Click on your Organisation name in the top navigation panel.
  2. Go to the **API Access** tab.
  3. Click **Create API Key**.


Give your key a descriptive name so you can remember what it's used for.
## Using the API Token[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#using-the-api-token "Direct link to Using the API Token")
Once you have your token, you need to include it in your API requests as an `Authorization` header. The token should be prefixed with `Api-Key`.

```


Authorization: Api-Key <API TOKEN FROM ORGANISATION PAGE>  



```

An API token acts with the permissions selected when it was created: either full organisation admin — able to manage all projects within that organisation — or a set of RBAC roles. Be sure to keep it secure and never expose it in client-side applications.
For SaaS customers, the base URL for the Management API is `https://api.flagsmith.com/`. If you are self-hosting, you will need to use your own API URL.
## OIDC trust relationships[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#oidc-trust-relationships "Direct link to OIDC trust relationships")
Trust relationships let a workload that already has an OIDC identity — for example, a GitHub Actions job — call the Management API without any stored secrets. The workload exchanges its OIDC token for a short-lived Flagsmith access token, in the same way cloud providers implement workload identity federation.
### Configuring a trust relationship[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#configuring-a-trust-relationship "Direct link to Configuring a trust relationship")
  1. Click on your Organisation name in the top navigation panel.
  2. Go to the **API Access** tab.
  3. Under **Trust relationships** , click **Add trust relationship** and pick a provider.


#### GitHub Actions[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#github-actions "Direct link to GitHub Actions")
The GitHub Actions form asks for a repository and, optionally, a GitHub environment and a workflow filename:
  * **Repository** : with the Flagsmith GitHub integration installed, pick the repository from a list — the trust relationship then pins the repository's ID. Without the integration, type the owner and name.
  * **GitHub environment** : if set, tokens must carry the matching `environment` claim, so the workflow job must run in that GitHub environment.
  * **Workflow filename** : if set, tokens must come from that workflow file — matched via the `workflow_ref` claim — regardless of branch or tag.
  * **Is admin / roles** : the permissions granted to exchanged tokens — either full organisation admin, or a set of RBAC roles, exactly as with Master API Keys.


The form shows a ready-made workflow snippet reflecting your configuration.
#### Other OIDC providers[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#other-oidc-providers "Direct link to Other OIDC providers")
The freeform option supports any OIDC identity provider, such as GitLab CI or Kubernetes:
  * **Trusted issuer URL** : the OIDC issuer. The issuer must serve OIDC discovery metadata over HTTPS.
  * **Expected audience** : the `aud` claim the token must carry. Each issuer and audience pair must be unique, so use a distinct audience per trust relationship.
  * **Claim matching rules** : additional claims the token must match. Values support `*` wildcards, and a rule matches if any of its values match. All rules must match.
  * **Is admin / roles** : as above.


### Exchanging a token[​](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#exchanging-a-token "Direct link to Exchanging a token")
`POST /api/v1/auth/oidc/token/` with the OIDC token in the request body:

```


curl -X POST 'https://api.flagsmith.com/api/v1/auth/oidc/token/' \  





  -H 'Content-Type: application/json' \  





  -d '{"token": "<OIDC TOKEN>"}'  



```

If you are self-hosting, replace `https://api.flagsmith.com` with your own API URL.
A successful exchange returns a short-lived access token:

```


{  





 "access_token": "<ACCESS TOKEN>",  





 "token_type": "Bearer",  





 "expires_in": 3600  





}  



```

Use it as a bearer token on Management API requests:

```


Authorization: Bearer <ACCESS TOKEN>  



```

Access tokens expire after one hour by default. Deleting a trust relationship, or changing its roles, applies to already-issued tokens immediately. Exchanged tokens cannot manage API keys or trust relationships.
[Previous Management API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/)[Next Code Examples](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/code-examples)
  * [Generating an API Token](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#generating-an-api-token)
  * [Using the API Token](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#using-the-api-token)
  * [OIDC trust relationships](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#oidc-trust-relationships)
    * [Configuring a trust relationship](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#configuring-a-trust-relationship)
    * [Exchanging a token](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview/management-api/authentication#exchanging-a-token)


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