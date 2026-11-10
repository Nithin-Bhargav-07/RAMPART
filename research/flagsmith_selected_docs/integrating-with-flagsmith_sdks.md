<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/sdks/ -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#__docusaurus_skipToContent_fallback)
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
      * [Client-Side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/)
      * [Server Side](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side)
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
  * SDKs


On this page
# SDKs Overview
Flagsmith ships with SDKs for a bunch of different programming languages. We also have a [REST API](https://docs.flagsmith.com/integrating-with-flagsmith/flagsmith-api-overview) that you can use if you want to consume the API directly.
Our SDKs are split into two different groups. These SDKs have different methods of operation due to the differences in their operating environment:
  1. **Client-side** (e.g. browser-based Javascript).
  2. **Server-side** (e.g. Java or Python).


tip
**Environment Keys** come in two different types: Client-side and Server-side keys. Make sure you use the correct key depending on the SDK you are using.
## Client-side SDKS[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdks "Direct link to Client-side SDKS")
Client-side SDKs run in web browsers or on mobile devices. These runtimes execute within _untrusted environments_. Anyone using the Javascript SDK in a web browser, for example, can find the Client-side SDK, create a new Identity, look at their flags and [potentially write Traits to the Identity](https://docs.flagsmith.com/administration-and-security/governance-and-compliance/security#preventing-client-sdks-from-setting-traits).
Client-side SDKs are also limited to the [types of data that they have access to](https://docs.flagsmith.com/best-practices/integration-approaches#segment-and-targeting-rules-are-not-leaked-to-the-client).
Client-side Environment keys are designed to be shared publicly, for example in your HTML/JS code that is sent to a web browser.
Client-side SDKs hit our [Edge API](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy) directly to retrieve their flags.
Read more about our Client-side SDKs for your language/platform:
  * [Javascript](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript)
  * [Android/Kotlin](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android)
  * [iOS/Swift](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios)
  * [React](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react)
  * [Next.js and SSR](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr)
  * [Flutter](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/flutter)


## Server-side SDKs[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-sdks "Direct link to Server-side SDKs")
[Server-side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side) run within _trusted environments_ - typically the server infrastructure that you have control over. Because of this, you should not share your Server-side Environment keys publicly; they should be treated as secret.
tip
The Server-side SDKs can operate in 2 different modes:
  1. Remote Evaluation
  2. Local Evaluation


It's important to understand which mode is right for your use case, and what the pros and cons of each one are. This is detailed below.
### Remote Evaluation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#remote-evaluation "Direct link to Remote Evaluation")
In this mode, every time the SDK needs to get Flags, it will make a request to the Flagsmith API to get the Flags for the particular request.
![Remote Evaluation Diagram](https://docs.flagsmith.com/assets/images/sdk-remote-evaluation-ced7e8065e5c5a003f069c38ab1f7c4c.svg)
Remote Evaluation is the default mode; initialise the SDK and you will be running in Remote Evaluation mode.
This is the same way that the [Client-side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdks) work.
### Local Evaluation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#local-evaluation "Direct link to Local Evaluation")
In this mode, all flag values are calculated locally, on your server. The Flagsmith SDK includes an implementation of the Flag Engine, and the engine runs within your server environment within the Flagsmith SDK.
![Local Evaluation Diagram](https://docs.flagsmith.com/assets/images/sdk-local-evaluation-75ace751464559afcfa32642c66a25cd.svg)
You have to configure the SDK to run in Local Evaluation mode. See the [SDK configuration options](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side#configuring-the-sdk) for details on how to do that in your particular language.
When the SDK is initialised in Local Evaluation mode, it grabs the entire set of details about the Environment from the Flagsmith API. For a given Environment, this includes:
  * Flags and flag values
  * Segments, segment rules, and segment overrides
  * Identity overrides


This full complement of Environment data enables the Flagsmith SDK to run the Flag Engine _locally_ and _natively_ within your server infrastructure.
info
**[Edge API](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy) only**: When using identity overrides in local evaluation:
  * Keep overrides count under 500.
  * Make sure your environment settings enable it.
  * Provide a full set of traits when requesting identity flags.


See [Pros, Cons and Caveats](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#for-local-evaluation).
tip
The SDK has to request all of the data about an Environment in order to run. Because some of this data could be sensitive (for example, your Segment Rules), the SDK requires a specific [Server-side Environment Key](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-sdk).
The benefits to doing this are mainly one of latency and performance. Your server-side code does not need to hit the Flagsmith API each time a user requests their flags - the flags can be computed locally. Hence it does not need to block and wait for a response back from the Flagsmith API.
In order to keep their Environment data up-to-date, SDKs running in Local Evaluation mode will poll the Flagsmith API regularly and update their local Environment data with any changes from the Flagsmith API. By default the SDK will poll the Flagsmith every 60 seconds; this rate is configurable within each SDK.
It's important to understand the [pros and cons](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#pros-cons-and-caveats) for running Local Evaluation.
All our Client-side SDKs run in Remote Evaluation mode only; they cannot run in Local Evaluation mode. The reason for this is down to data sensitivity. Because some of this data could be sensitive (for example, your Segment Rules), we only allow Client-side SDKs to run in Remote Evaluation mode.
Because Clients are almost always operating remotely from your server infrastructure, there is little benefit to them running in Local Evaluation mode.
## Networking Model[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#networking-model "Direct link to Networking Model")
When are network requests made, and when do you need to consider network latency? It depends on your evaluation mode, and whether you are using Client-side or Server-side SDKs!
### Remote Evaluation Network Model[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#remote-evaluation-network-model "Direct link to Remote Evaluation Network Model")
#### Client-side Network Model[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-network-model "Direct link to Client-side Network Model")
  * By default, client-side SDKs will initialise and retrieve all the Flags for an Environment and store them in local memory. Flag evaluations within the SDK are then a simple lookup in memory with no associated network call.
  * If the context of an Identity changes, for example if a new Trait is added to the Identity, the SDK will make a new call to the Flagsmith API to update the Traits of the Identity and receive new Flags, as the value of those flags may have changed. This happens in one network call.
  * If an entirely new Identity is provided, the SDK will make a new call to the Flagsmith API to receive new Flags.
  * Other than the above two points, the SDK will not make further network requests to the Flagsmith API. If you wish you can manually trigger a network call in code and refresh Flags locally.


tip
Exact Client-side specifics of initialisation and Flag retrieval depends on the language and platform. Check the docs for the relevant language platform for details.
#### Server-side Network Model[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-network-model "Direct link to Server-side Network Model")
  * Flagsmith server-side SDKs do not store Flags in local memory. Every Flag evaluation in your code will trigger a network request.


If this approach does not work for you (generally for reasons of latency or overly chatty networking) you should consider Local Evaluation mode (explained below) or the [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy).
### Local Evaluation Network Model[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#local-evaluation-network-model "Direct link to Local Evaluation Network Model")
Local Evaluation mode is only available with Server-side SDKs.
  * When the SDK is initialised, it will make a network request to the Flagsmith API to receive all the Environment data it needs to run Local Evaluations. The SDK receives a single JSON document with all this data.
  * Future evaluations are all computed locally within the SDK runtime. This means they are extremely fast as there is no network latency to account for.
  * No further network calls take place for 60 seconds.
  * After 60 seconds have elapsed, the SDK will refresh the JSON Environment Document with a network call to the Flagsmith API.


## The Environment Document[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#the-environment-document "Direct link to The Environment Document")
The Environment Document in the context of Flagsmith is a structured JSON file containing all the configuration settings for feature flags within a single Environment, such as development, staging, and production. It typically includes details like feature names, identities, rules, and associated metadata.
This document serves as a source of truth for managing feature flags across various situations, allowing developers to easily control feature rollout and behaviour without redeploying code. JSON Environment Documents are primarily used with Local Evaluation and Offline Mode.
The Environment Document schema can be found in our [Swagger docs](https://api.flagsmith.com/api/v1/docs/) - search for `/api/v1/environment-document`.
A sample document is below.

```


{  





 "id": 30156,  





 "api_key": "npfo95nMwUw8cjHXdHi2hG",  





 "project": {  





  "id": 11590,  





  "name": "Edge API E2E",  





  "organisation": {  





   "id": 13,  





   "name": "Flagsmith",  





   "feature_analytics": false,  





   "stop_serving_flags": false,  





   "persist_trait_data": true  





  },  





  "hide_disabled_flags": false,  





  "segments": [],  





  "enable_realtime_updates": false,  





  "server_key_only_feature_ids": []  





 },  





 "feature_states": [  





  {  





   "feature": {  





    "id": 48865,  





    "name": "example_feature",  





    "type": "STANDARD"  





   },  





   "enabled": false,  





   "django_id": 266961,  





   "feature_segment": null,  





   "featurestate_uuid": "d7303252-33a7-4991-b20f-8564959e42c8",  





   "feature_state_value": "test2",  





   "multivariate_feature_state_values": []  





  },  





  {  





   "feature": {  





    "id": 48866,  





    "name": "example_mv_feature",  





    "type": "MULTIVARIATE"  





   },  





   "enabled": false,  





   "django_id": 266962,  





   "feature_segment": null,  





   "featurestate_uuid": "5d688e14-4e5e-47e5-9c53-b452ac9e5f16",  





   "feature_state_value": "control",  





   "multivariate_feature_state_values": [  





    {  





     "multivariate_feature_option": {  





      "value": "variant1",  





      "id": 6596  





     },  





     "percentage_allocation": 10.0,  





     "id": 20957,  





     "mv_fs_value_uuid": "6d96689d-9b1b-4507-9894-b6a0903084f8"  





    },  





    {  





     "multivariate_feature_option": {  





      "value": "variant2",  





      "id": 6595  





     },  





     "percentage_allocation": 10.0,  





     "id": 20956,  





     "mv_fs_value_uuid": "6227b016-4221-42a9-89e6-7c31a6987a8c"  





    }  





   ]  





  }  





 ],  





 "identity_overrides": [],  





 "name": "E2E",  





 "allow_client_traits": true,  





 "updated_at": "2024-04-18T08:16:20.678868+00:00",  





 "hide_sensitive_data": false,  





 "hide_disabled_flags": null,  





 "use_identity_composite_key_for_hashing": true,  





 "amplitude_config": null,  





 "dynatrace_config": null,  





 "heap_config": null,  





 "mixpanel_config": null,  





 "rudderstack_config": null,  





 "segment_config": null,  





 "webhook_config": null  





}  



```

## API Keys[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#api-keys "Direct link to API Keys")
Flagsmith has three different type of SDK Key.
### Client-Side SDK[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdk "Direct link to Client-Side SDK")
Client-side SDK Keys give both client-side SDKs and server-side SDKs access to [Remote Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#remote-evaluation) mode.
These keys are not secret and can be considered public.
### Server-Side SDK[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-sdk "Direct link to Server-Side SDK")
Server-side SDK Keys give server-side SDKs access to [Local Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#local-evaluation) mode.
These keys are secret and should not be shared.
### Management API[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#management-api "Direct link to Management API")
Management API keys are used to interact with the Flagsmith API directly. These keys can be used in the following situations:
  * If you want to work with Flagsmith programatically, for example when creating and deleting Environments as part of a CI/CD process.
  * When using the [Terraform Provider](https://docs.flagsmith.com/third-party-integrations/ci-cd/terraform).


These keys are secret and should not be shared.
### Client-side SDK approaches[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdk-approaches "Direct link to Client-side SDK approaches")
Since Client-side SDKs will generally be associated with a single Identity (the person who owns the client device!), a common pattern for networking implementation is:
  1. The user launches your application for the first time. Since your application does not know who they are, a call to get the default Environment Flags is made by the Flagsmith SDK.
  2. After the user logs in, make a second request to get the Flags with the new user Identity.
  3. Cache these flags locally on the device.
  4. Upon subsequent application launches, immediately read the flags from the cached store from step 3 and use those as your application Flag values.
  5. In the background make a request to Flagsmith to refresh their Flags.
  6. Update both your application and the local cache with these fresh flags.


### Things to note[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#things-to-note "Direct link to Things to note")
  * Flagsmith always returns **all** Environment Flags during API calls. In fact, there is no way to request the state of a single flag via our API.
  * The 60 second polling time in Local Evaluation mode is configurable.
  * You can provide your own caching layer (with a short TTL) in front of Local Evaluation mode requests if you wish - this is not uncommon.


## Pros, Cons and Caveats[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#pros-cons-and-caveats "Direct link to Pros, Cons and Caveats")
### For Remote Evaluation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#for-remote-evaluation "Direct link to For Remote Evaluation")
  * Identities are persisted within the Flagsmith Datastore.
  * Identity overrides specified within the Dashboard.
  * All Integrations work as designed.


### For Local Evaluation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#for-local-evaluation "Direct link to For Local Evaluation")
tip
When running in Local Evaluation mode, our SDKs expect to be run as long-lived processes. Serverless platforms like AWS Lambda either break this contract or make it much more complicated. As a result, we do not recommend running our SDKs in Local Evaluation mode on top of platforms like Lambda where you do not have complete control over process lifetimes.
Our [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy) is a good candidate if you need to run local evaluation mode alongside serverless platforms.
The benefit of running in Local Evaluation mode is that you can process flag evaluations much more efficiently as they are all computed locally.
  * Make sure **Environment Settings > SDK Settings > Use identity overrides in local evaluation** is toggled on. To keep evaluation consistent, it's off by default for projects created before January 2024.
  * Identities and their Traits are **not** read from or written to the Flagsmith API, and so are not persisted in the datastore. This means that you have to provide the full complement of Traits when requesting the Flags for a particular Identity. Our SDKs all provide relevant methods to achieve this.
  * [Analytics-based Integrations](https://docs.flagsmith.com/third-party-integrations#analytics--data-platforms) do not run.
  * [Flag Analytics](https://docs.flagsmith.com/managing-flags/flag-analytics) do still work, if enabled within the [SDK setup](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side#configuring-the-sdk).
  * **[Edge API](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy) only**: Currently, Flagsmith SDKs support up to ~500 identity overrides, depending on flag value sizes and segment count, when used with Edge API. If you store more than 1MB of environment document data, you will need to query the Edge API endpoint directly and use pagination:



```


curl https://edge.api.flagsmith.com/api/v1/environment-document \  





  -H 'X-Environment-Key: <Your server-side environment key>' \  





  --verbose  



```

The `link` response header will contain the url to next page:

```


Content-Type: application/json  





...  





link: </api/v1/environment-document/?page_id=identity_override%3A60074%lastreadid>; rel="next"  





...  



```

[Previous Integration Overview](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)[Next Client-Side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/)
  * [Client-side SDKS](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdks)
  * [Server-side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-sdks)
    * [Remote Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#remote-evaluation)
    * [Local Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#local-evaluation)
  * [Networking Model](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#networking-model)
    * [Remote Evaluation Network Model](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#remote-evaluation-network-model)
    * [Local Evaluation Network Model](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#local-evaluation-network-model)
  * [The Environment Document](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#the-environment-document)
  * [API Keys](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#api-keys)
    * [Client-Side SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdk)
    * [Server-Side SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#server-side-sdk)
    * [Management API](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#management-api)
    * [Client-side SDK approaches](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#client-side-sdk-approaches)
    * [Things to note](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#things-to-note)
  * [Pros, Cons and Caveats](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#pros-cons-and-caveats)
    * [For Remote Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#for-remote-evaluation)
    * [For Local Evaluation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks#for-local-evaluation)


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