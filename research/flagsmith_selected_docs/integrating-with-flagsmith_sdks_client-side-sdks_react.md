<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#__docusaurus_skipToContent_fallback)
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
  * React and React Native


On this page
# Flagsmith React SDK
This library includes React/React Native Hooks allowing you to query individual features and flags that limit re-renders.
Example applications for a variety of React, React Native and Next.js can be found here:
  * [Usage with React](https://github.com/Flagsmith/flagsmith-js-examples/tree/main/react)
  * [Usage with React Native](https://github.com/Flagsmith/flagsmith-js-examples/tree/main/reactnative)
  * [Usage with Next.js](https://github.com/Flagsmith/flagsmith-js-examples/tree/main/nextjs)


## Installation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#installation "Direct link to Installation")
### NPM[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#npm "Direct link to NPM")

```


npm i @flagsmith/flagsmith --save  



```

### NPM for React Native[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#npm-for-react-native "Direct link to NPM for React Native")
tip
The React Native SDK shares the exact same implementation of Flagsmith, however, requires an implementation of AsyncStorage to be provided (e.g. @react-native-community/async-storage) in order to utilise analytics and caching. See [here](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#initialisation-options).

```


npm i @flagsmith/react-native --save  



```

## Basic Usage[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#basic-usage "Direct link to Basic Usage")
The SDK is initialised against a single environment. You can find your Client-side Environment Key in the Environment settings page.
### Step 1: Wrapping your application with Flagsmith Provider[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-1-wrapping-your-application-with-flagsmith-provider "Direct link to Step 1: Wrapping your application with Flagsmith Provider")
Wrapping your application with our FlagsmithProvider component provides a React Context throughout your application so that you can use the hooks `useFlagsmith` and `useFlags`.

```


import flagsmith from '@flagsmith/flagsmith'  





import {FlagsmithProvider} from '@flagsmith/flagsmith/react'  





  





export function AppRoot() {  





  <FlagsmithProvider options={{  





      environmentID: "<YOUR_ENVIRONMENT_KEY>",  





  }} flagsmith={flagsmith}>  





    {...}  





  </FlagsmithProvider>  





};  



```

Providing options to the Flagsmith provider will initialise the client, the API reference for these options can be found [here](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#initialisation-options).
Initialising before rendering the FlagsmithProvider
If you wish to initialise the Flagsmith client before React rendering (e.g. in redux, or SSR) you can do so by calling [flagsmith.init](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-initialising-the-sdk) and provide no options property to the FlagsmithProvider component.
### Step 2: Using useFlags to access feature values and enabled state[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-2-using-useflags-to-access-feature-values-and-enabled-state "Direct link to Step 2: Using useFlags to access feature values and enabled state")
Components that have been wrapped in a FlagsmithProvider will be able to evaluate feature values and enabled state as well as user traits via the `useFlags` hook.

```


import { useFlags } from '@flagsmith/flagsmith/react';  





  





export function MyComponent() {  





 const flags = useFlags(['font_size'], ['example_trait']); // only causes re-render if specified flag values / traits change  





 return (  





  <div className="App">  





   font_size: {flags.font_size.value}  





   example_trait: {flags.example_trait}  





  </div>  





 );  





}  



```

## useFlags API Reference[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflags-api-reference "Direct link to useFlags API Reference")

```


useFlags(requiredFlags:string[], requiredTraits?:string[])=> {[key:string]: IFlagsmithTrait  or IFlagsmithFeature}  



```

You can find the exact definitions of these types [in the SDK](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts).
## FlagsmithProvider API Reference[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#flagsmithprovider-api-reference "Direct link to FlagsmithProvider API Reference")  
| Property  | Description  | Required  | Default Value  |  
| --- | --- | --- | --- |  
| `flagsmith: IFlagsmith`  | Defines the flagsmith instance that the provider will use.  | **YES**  | null  |  
|  `options?: ` IInitConfig  | Initialisation options to use. If you don't provide this you will have to call flagsmith.init elsewhere.  |   | null  |  
| `serverState?: IState`  | Used to pass an initial state, in most cases as a result of SSR flagsmith.getState(). See [Next.js and SSR](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr)  |   | null  |  
### Step 3: Using useFlagsmith to access the Flagsmith instance[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-3-using-useflagsmith-to-access-the-flagsmith-instance "Direct link to Step 3: Using useFlagsmith to access the Flagsmith instance")
Components that have been wrapped in a FlagsmithProvider will be able to access the instance of Flagsmith via the `useFlagsmith` hook.

```


import React from 'react';  





import { useFlags, useFlagsmith } from '@flagsmith/flagsmith/react';  





  





export function MyComponent() {  





 const flags = useFlags(['font_size'], ['example_trait']); // only causes re-render if specified flag values / traits change  





 const flagsmith = useFlagsmith();  





 const identify = () => {  





  // This will re-render the component if the user has the trait example_trait or they have a different feature value for font_size  





  flagsmith.identify('flagsmith_sample_user');  





 };  





 const logout = () => {  





  // This will re-render the component if the user has the trait example_trait or they have a different feature value for font_size  





  flagsmith.logout();  





 };  





 return (  





  <div className="App">  





   font_size: {flags.font_size?.value}  





   example_trait: {flags.example_trait}  





   {flagsmith.identity ? <button onClick={logout}>Logout</button> : <button onClick={identify}>Identify</button>}  





  </div>  





 );  





}  



```

## useFlagsmith API Reference[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflagsmith-api-reference "Direct link to useFlagsmith API Reference")
This allows you to access the SDK instance that is used within the FlagsmithProvider.

```


useFlagsmith()=> IFlagsmith  



```

## useFlagsmithLoading API Reference[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflagsmithloading-api-reference "Direct link to useFlagsmithLoading API Reference")
This hook allows you to access the [SDK loading state](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#flagsmith-loading-state).

```


useFlagsmithLoading()=> LoadingState  



```

[Previous Next.js and SSR](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr)[Next Server Side](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side)
  * [Installation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#installation)
    * [NPM](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#npm)
    * [NPM for React Native](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#npm-for-react-native)
  * [Basic Usage](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#basic-usage)
    * [Step 1: Wrapping your application with Flagsmith Provider](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-1-wrapping-your-application-with-flagsmith-provider)
    * [Step 2: Using useFlags to access feature values and enabled state](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-2-using-useflags-to-access-feature-values-and-enabled-state)
  * [useFlags API Reference](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflags-api-reference)
  * [FlagsmithProvider API Reference](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#flagsmithprovider-api-reference)
    * [Step 3: Using useFlagsmith to access the Flagsmith instance](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#step-3-using-useflagsmith-to-access-the-flagsmith-instance)
  * [useFlagsmith API Reference](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflagsmith-api-reference)
  * [useFlagsmithLoading API Reference](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflagsmithloading-api-reference)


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