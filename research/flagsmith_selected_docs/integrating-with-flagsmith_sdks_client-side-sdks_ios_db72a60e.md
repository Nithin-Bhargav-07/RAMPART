<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#__docusaurus_skipToContent_fallback)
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
  * iOS / Swift


On this page
# Flagsmith iOS SDK
This library can be used with iOS and Mac applications. The source code for the client is available on [GitHub](https://github.com/flagsmith/flagsmith-ios-client).
## Installation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#installation "Direct link to Installation")
CocoaPods
Add the Flagsmith SDK as a dependency to your Podfile:

```
pod 'FlagsmithClient', '~> 3.10.1'
```

Swift Package Manager
Add the Flagsmith SDK as a dependency to your Package.swift file:

```
dependencies: [
  .package(url: "https://github.com/Flagsmith/flagsmith-ios-client.git", from: "3.10.1"),
]
```

Alternatively, you can add the Flagsmith SDK as a dependency from its repository URL using Xcode:

```


https://github.com/Flagsmith/flagsmith-ios-client.git  



```

## Basic Usage[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#basic-usage "Direct link to Basic Usage")
The SDK is initialised against a single environment within a project on <https://flagsmith.com>, for example the Development or Production environment. You can find your Client-side Environment Key in the Environment settings page.
### Initialization[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#initialization "Direct link to Initialization")
Within your application delegate (usually _AppDelegate.swift_) add:

```


import FlagsmithClient  



```


```


func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {  





  





Flagsmith.shared.apiKey = "<YOUR_ENVIRONMENT_KEY>"  





// The rest of your launch method code  





}  



```

Now you are all set to retrieve feature flags from your project. For example to list and print all flags:

```


Flagsmith.shared.getFeatureFlags() { (result) in  





    switch result {  





    case .success(let flags):  





        for flag in flags {  





            let name = flag.feature.name  





            let value = flag.value?.stringValue  





            let enabled = flag.enabled  





            print(name, "= enabled:", enabled, "value:", value ?? "nil")  





        }  





    case .failure(let error):  





        print(error)  





    }  





}  



```

Note that you can use:
  * `flag.value?.stringValue`
  * `flag.value?.intValue`


Based on your desired type.
To retrieve a feature flag boolean value by its name:

```


Flagsmith.shared.hasFeatureFlag(withID: "test_feature1", forIdentity: nil) { (result) in  





    print(result)  





}  



```

To retrieve a config value by its name:

```


Flagsmith.shared.getFeatureValue(withID: "test_feature2", forIdentity: nil) { (result) in  





    switch result {  





    case .success(let value):  





        print(value ?? "nil")  





    case .failure(let error):  





        print(error)  





    }  





}  



```

These methods can also specify a particular identity to retrieve the values for a user registration. See [Identities](https://docs.flagsmith.com/flagsmith-concepts/identities) , using the **forIdentity** parameter.
To retrieve a trait for a particular identity (see [Traits](https://docs.flagsmith.com/flagsmith-concepts/identities#identity-traits)):

```


Flagsmith.shared.getTraits(forIdentity: "test_user@test.com") {(result) in  





    switch result {  





    case .success(let traits):  





        for trait in traits {  





            let name = trait.key  





            let value = trait.value  





            print(name, "=", value)  





        }  





    case .failure(let error):  





        print(error)  





    }  





}  



```

To retrieve a flag for a particular identity:

```


Flagsmith.shared.getFeatureFlags(forIdentity: "test_user@test.com") {(result) in  





    switch result {  





    case .success(let flags):  





        for flag in flags {  





            let name = flag.feature.name  





            let value = flag.value?.stringValue  





            let enabled = flag.enabled  





            print(name, "= enabled:", enabled, "value:", value ?? "nil")  





        }  





    case .failure(let error):  





        print(error)  





    }  





}  



```

If you would prefer to do this using async/await you can do the following:

```


let flags = try await Flagsmith.shared.getFeatureFlags(forIdentity: "test_user@test.com")  





for flag in flags {  





    let name = flag.feature.name  





    let value = flag.value?.stringValue  





    let enabled = flag.enabled  





    print(name, "= enabled:", enabled, "value:", value ?? "nil")  





}  



```

You can also retrieve flags for a particular identity and set traits at the same time:

```


Flagsmith.shared.getFeatureFlags(forIdentity: "test_user@test.com", traits: [Trait(key: "selected_tint_color", value: "orange")]) {(result) in  





    switch result {  





    case .success(let flags):  





        for flag in flags {  





            let name = flag.feature.name  





            let value = flag.value?.stringValue  





            let enabled = flag.enabled  





            print(name, "= enabled:", enabled, "value:", value ?? "nil")  





        }  





    case .failure(let error):  





        print(error)  





    }  





}  



```

If you would prefer to do this using async/await you can do the following:

```


let flags = try await Flagsmith.shared.getFeatureFlags(forIdentity: "test_user@test.com", traits: [Trait(key: "selected_tint_color", value: "orange")])  





for flag in flags {  





    let name = flag.feature.name  





    let value = flag.value?.stringValue  





    let enabled = flag.enabled  





    print(name, "= enabled:", enabled, "value:", value ?? "nil")  





}  



```

## Override Default Configuration[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#override-default-configuration "Direct link to Override Default Configuration")
In `AppDelegate.swift`:

```


func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {  





    // Override point for customization after application launch.  





    Flagsmith.shared.apiKey = "<add your API key from the Flagsmith settings page>"  





  





    // set cache on / off (defaults to off)  





    Flagsmith.shared.cacheConfig.useCache = true  





  





    // set custom cache to use (defaults to shared URLCache)  





    //Flagsmith.shared.cacheConfig.cache = <CUSTOM_CACHE>  





  





    // set skip API on / off (defaults to off)  





    Flagsmith.shared.cacheConfig.skipAPI = false  





  





    // set cache TTL in seconds (defaults to 0, i.e. infinite)  





    Flagsmith.shared.cacheConfig.cacheTTL = 90  





  





    // set analytics on or off  





    Flagsmith.shared.enableAnalytics = true  





  





    // set the analytics flush period in seconds  





    Flagsmith.shared.analyticsFlushPeriod = 10  





  





    Flagsmith.shared.getFeatureFlags() { (result) in  





        print(result)  





    }  





    Flagsmith.shared.hasFeatureFlag(withID: "freeze_delinquent_accounts") { (result) in  





        print(result)  





    }  





    //Flagsmith.shared.setTrait(Trait(key: "<my_key>", value: "<my_value>"), forIdentity: "<my_identity>") { (result) in print(result) }  





    //Flagsmith.shared.getIdentity("<my_key>") { (result) in print(result) }  





    return true  





}  



```

## Swift Concurrency[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#swift-concurrency "Direct link to Swift Concurrency")
When running with Swift version 5.5.2 and greater (Xcode 13.2), `async` versions of the Flagsmith API become available. These are provided using the generic [`withCheckedThrowingContinuation(function:_:)`](https://developer.apple.com/documentation/swift/3814989-withcheckedthrowingcontinuation) Swift api, to wrap the closure based syntax. The `async`/`await` syntax provides a streamlined execution flow leading to greater code clarity. For example:

```


/// (Example) Setup the app based on the available feature flags.  





func determineAppConfiguration() async throws {  





    let flagsmith = Flagsmith.shared  





  





    if try await flagsmith.hasFeatureFlag(withID: "ab_test_enabled") {  





        if let theme = try await flagsmith.getFeatureValue(withID: "app_theme") {  





            setTheme(theme)  





        } else {  





            let flags = try await flagsmith.getFeatureFlags()  





                processFlags(flags)  





        }  





    } else {  





        let trait = Trait(key: "selected_tint_color", value: "orange")  





        let identity = "4DDBFBCA-3B6E-4C59-B107-954F84FD7F6D"  





        try await flagsmith.setTrait(trait, forIdentity: identity)  





    }  





}  



```

## Providing Default Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#providing-default-flags "Direct link to Providing Default Flags")
You can define default flag values when initialising the SDK. This ensures that your application works as intended in the event that it cannot receive a response from our API.

```


// set default flags  





Flagsmith.shared.defaultFlags = [Flag(featureName: "feature_a", enabled: false),  





                                    Flag(featureName: "font_size", intValue:12, enabled: true),  





                                    Flag(featureName: "my_name", stringValue:"Testing", enabled: true)]  



```

### Cache[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#cache "Direct link to Cache")
By default, the cache is off. When turned on, Flagsmith will cache all flags returned by the API (to permanent storage), and in case of a failed response, fall back on the cached values. The cache can be turned off or on using:

```


// set cache on / off (defaults to off)  





Flagsmith.shared.cacheConfig.useCache = true  



```

You can also set a TTL for the cache (in seconds), and request that Flagsmith skip calling the API if a valid cache is present

```


// set skip API on / off (defaults to off)  





Flagsmith.shared.cacheConfig.skipAPI = false  





  





// set cache TTL in seconds (defaults to 0, i.e. infinite)  





Flagsmith.shared.cacheConfig.cacheTTL = 0  



```

If more customisation is required, you can override the cache implemention with your own subclass of [URLCache](https://developer.apple.com/documentation/foundation/urlcache), using the following code.

```


// set custom cache to use (defaults to shared URLCache)  





Flagsmith.shared.cacheConfig.cache = <CUSTOM_CACHE_IMPLEMENTATION>  



```

### Real Time Updates[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#real-time-updates "Direct link to Real Time Updates")
By default, real-time updates are disabled. When enabled the SDK will listen for changes to flags and update the cache as needed. If you want to enable real-time updates you can do so by setting the following flag:

```


Flagsmith.shared.enableRealTimeUpdates = true  



```

It's possible to listen to updates in real time from the SDK using the `flagStream` property.

```


func subscribeToFlagUpdates() {  





    Task {  





        for await updatedFlags in flagsmith.flagStream {  





            DispatchQueue.main.async {  





                flags = updatedFlags  





            }  





        }  





    }  





}  



```

You can find an example of this functionality in the Flagsmith iOS Example app, which should work on your own data if you replace your Environment Key in the `AppDelegate.swift` file.
## Override default configuration[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#override-default-configuration-1 "Direct link to Override default configuration")
By default, the client uses a default configuration. You can override the configuration as follows:
Override just the default API URI with your own:

```


func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {  





  





    Flagsmith.shared.apiKey = "<YOUR_API_KEY>"  





    Flagsmith.shared.baseURL = "https://flagsmith.example.com/api/v1/"  





    Flagsmith.eventSourceBaseURL = "https://realtime.flagsmith.example.com/"  





    // The rest of your launch method code  





}  



```

[Previous Flutter](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/flutter)[Next JavaScript](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript)
  * [Installation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#installation)
  * [Basic Usage](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#basic-usage)
    * [Initialization](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#initialization)
  * [Override Default Configuration](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#override-default-configuration)
  * [Swift Concurrency](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#swift-concurrency)
  * [Providing Default Flags](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#providing-default-flags)
    * [Cache](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#cache)
    * [Real Time Updates](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#real-time-updates)
  * [Override default configuration](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios#override-default-configuration-1)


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