<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#__docusaurus_skipToContent_fallback)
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
        * [Android / Kotlin](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android)
        * [Flutter](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/flutter)
        * [iOS / Swift](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios)
        * [JavaScript](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript)
        * [Next.js and SSR](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr)
        * [React and React Native](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react)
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
  * [SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/)
  * [Client-Side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/)
  * Android / Kotlin


On this page
# Flagsmith Android/Kotlin SDK
This SDK can be used for Android applications written in Kotlin. The source code for the client is available on [GitHub](https://github.com/Flagsmith/flagsmith-kotlin-android-client/).
## Installation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#installation "Direct link to Installation")
### Gradle[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#gradle "Direct link to Gradle")

```


repositories {  





    google()  





    mavenCentral()  





}  



```

In your project path `app/build.gradle` add a new dependency:

```
implementation("com.flagsmith:flagsmith-kotlin-android-client:1.9.0")
```

## Basic Usage[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#basic-usage "Direct link to Basic Usage")
The SDK is initialised against a single environment within a project on <https://flagsmith.com>, for example the Development or Production environment. You can find your Client-side Environment Key in the Environment settings page.
## Initialization[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#initialization "Direct link to Initialization")
### Within your Activity inside `onCreate()`[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#within-your-activity-inside-oncreate "Direct link to within-your-activity-inside-oncreate")

```


lateinit var flagsmith : Flagsmith  





  





override fun onCreate(savedInstanceState: Bundle?) {  





    initFlagsmith();  





}  





  





private fun initFlagsmith() {  





    flagsmith = Flagsmith(environmentKey = FlagsmithConfigHelper.environmentDevelopmentKey, context = context)  





}  



```

## Custom configuration[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#custom-configuration "Direct link to Custom configuration")
The Flagsmith SDK has various parameters for initialisation. Most of these are optional, and allow you to configure the Flagsmith SDK to your specific needs:
  * `environmentKey` Take this API key from the Flagsmith dashboard and pass here
  * `baseUrl` By default we'll connect to the Flagsmith backend, but if you self-host you can configure here
  * `context` The current Context is required to use the Flagsmith Analytics functionality
  * `enableAnalytics` Enable analytics - default true. Disable this if you'd like to avoid the use of Context
  * `analyticsFlushPeriod` The period in seconds between attempts by the Flagsmith SDK to push analytic events to the server
  * `enableRealtimeUpdates` Enable the SDK to receive updates to features in real time while the app is running
  * `defaultFlags` Provide default flags the the SDK to ensure values are availble when no network connection can be made
  * `cacheConfig` Disabled by default, but when enabled will allow Flagsmith to fall back to cached values when no network connection can be made
  * `request / read / writeTimeoutSeconds` Fine-grained control of the HTTP timeouts used inside the Flagsmith SDK


## Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#flags "Direct link to Flags")
Now you are all set to retrieve feature flags from your project. To list and print all flags:

```


flagsmith.getFeatureFlags { result ->  





    result.fold(  





        onSuccess = { flagList ->  





            Log.i("Flagsmith", "Current flags:")  





            flagList.forEach { Log.i("Flagsmith", "- ${it.feature.name} - enabled: ${it.enabled} value: ${it.featureStateValue ?: "not set"}") }  





        },  





        onFailure = { err ->  





            Log.e("Flagsmith", "Error getting feature flags", err)  





        })  





}  



```

### Get Flags for an Identity[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-flags-for-an-identity "Direct link to Get Flags for an Identity")
To get feature flags for a specific identity:

```


flagsmith.getFeatureFlags(identity = "test-user@gmail.com") { result ->  





    result.fold(  





        onSuccess = { flagList ->  





            Log.i("Flagsmith", "Current flags:")  





            flagList.forEach { Log.i("Flagsmith", "- ${it.feature.name} - enabled: ${it.enabled} value: ${it.featureStateValue ?: "not set"}") }  





        },  





        onFailure = { err ->  





            Log.e("Flagsmith", "Error getting feature flags", err)  





        })  





}  



```

You can also get flags for an identity and set the traits at the same time:

```


flagsmith.getFeatureFlags(identity = "test-user@gmail.com", traits = listOf(Trait(key = "set-from-client", value = "12345"))) { result ->  





    result.fold(  





        onSuccess = { flagList ->  





            Log.i("Flagsmith", "Current flags:")  





            flagList.forEach { Log.i("Flagsmith", "- ${it.feature.name} - enabled: ${it.enabled} value: ${it.featureStateValue ?: "not set"}") }  





        },  





        onFailure = { err ->  





            Log.e("Flagsmith", "Error getting feature flags", err)  





        })  





}  



```

### Get Flag Object by `featureId`[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-flag-object-by-featureid "Direct link to get-flag-object-by-featureid")
To retrieve a feature flag boolean value by its name:

```


flagsmith.hasFeatureFlag(forFeatureId = "test_feature1") { result ->  





    val isEnabled = result.getOrDefault(true)  





    Log.i("Flagsmith", "test_feature1 is enabled? $isEnabled")  





}  



```

### Create a Trait for a user identity[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#create-a-trait-for-a-user-identity "Direct link to Create a Trait for a user identity")

```


flagsmith.setTrait(Trait(key = "set-from-client", value = "12345"), identity = "test@test.com") { result ->  





    result.fold(  





        onSuccess = { _ ->  





            Log.i("Flagsmith", "Successfully set trait")  





  





        },  





        onFailure = { err ->  





            Log.e("Flagsmith", "Error setting trait", err)  





        })  





}  



```

### Get all Traits[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-all-traits "Direct link to Get all Traits")
To retrieve a trait for a particular identity as explained here [Traits](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-traits)

```


flagsmith.getTraits(identity = "test@test.com") { result ->  





    result.fold(  





        onSuccess = { traits ->  





            traits.forEach {  





                Log.i("Flagsmith", "Trait - ${it.key} : ${it.traitValue}")  





            }  





        },  





        onFailure = { err ->  





            Log.e("Flagsmith", "Error getting traits", err)  





        })  





}  



```

### Providing Default Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#providing-default-flags "Direct link to Providing Default Flags")
You can define default flag values when initialising the SDK. This ensures that your application works as intended in the event that it cannot receive a response from our API.

```


val defaultFlags = listOf(  





    Flag(  





        feature = Feature(  





            id = 345345L,  





            name = "Flag 1",  





            createdDate = "2023‐07‐07T09:07:16Z",  





            description = "Flag 1 description",  





            type = "CONFIG",  





            defaultEnabled = true,  





            initialValue = "true"  





        ), enabled = true, featureStateValue = "value1"  





    ),  





    Flag(  





        feature = Feature(  





            id = 34345L,  





            name = "Flag 2",  





            createdDate = "2023‐07‐07T09:07:16Z",  





            description = "Flag 2 description",  





            type = "CONFIG",  





            defaultEnabled = true,  





            initialValue = "true"  





        ), enabled = true, featureStateValue = "value2"  





    ),  





)  





  





// Then pass these during initialisation:  





flagsmith = Flagsmith(  





    environmentKey = FlagsmithConfigHelper  environmentDevelopmentKey,  





    defaultFlags = defaultFlags,  





    context = context)  





  



```

### Cache[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#cache "Direct link to Cache")
By default, the cache is off. When turned on, Flagsmith will cache all flags returned by the API (to permanent storage), and in case of a failed response, fall back on the cached values. The cache can be turned off or on during initialisation:

```


flagsmith = Flagsmith(  





    environmentKey = FlagsmithConfigHelper  environmentDevelopmentKey,  





    cacheConfig = FlagsmithCacheConfig(enableCache = true)  





    context = context)  



```

You can also set a TTL for the cache (in seconds) for finer control:

```


FlagsmithCacheConfig (  





    enableCache = true,  





    cacheTTLSeconds = 3600L, // 1 hour  





    val cacheSize = 1024L * 1024L, // 1 MB  





)  



```

## Override the default base URL[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#override-the-default-base-url "Direct link to Override the default base URL")
By default, the client uses a default configuration. You can override the configuration as follows. If you're also using realtime flag updates in your hosted environment you'll also need to pass the eventSourceUrl in a similar fashion:

```


        flagsmith = Flagsmith(  





            environmentKey = Helper.environmentDevelopmentKey,  





            context = context,  





            baseUrl = "https://flagsmith.example.com/api/v1/"),  





            eventSourceUrl = "https://realtime.flagsmith.example.com/"  



```

[Previous Client-Side SDKs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/)[Next Flutter](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/flutter)
  * [Installation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#installation)
    * [Gradle](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#gradle)
  * [Basic Usage](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#basic-usage)
  * [Initialization](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#initialization)
    * [Within your Activity inside `onCreate()`](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#within-your-activity-inside-oncreate)
  * [Custom configuration](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#custom-configuration)
  * [Flags](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#flags)
    * [Get Flags for an Identity](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-flags-for-an-identity)
    * [Get Flag Object by `featureId`](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-flag-object-by-featureid)
    * [Create a Trait for a user identity](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#create-a-trait-for-a-user-identity)
    * [Get all Traits](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#get-all-traits)
    * [Providing Default Flags](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#providing-default-flags)
    * [Cache](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#cache)
  * [Override the default base URL](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/android#override-the-default-base-url)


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