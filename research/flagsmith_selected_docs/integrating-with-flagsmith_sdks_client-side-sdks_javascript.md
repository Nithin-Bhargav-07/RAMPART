<!-- Source: https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript -->

[Skip to main content](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#__docusaurus_skipToContent_fallback)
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
  * JavaScript


On this page
# Flagsmith JavaScript SDK
This library can be used with pure JavaScript, React (and all other popular frameworks/libraries) and React Native projects. The source code for the client is available on [GitHub](https://github.com/flagsmith/flagsmith-js-client).
Example applications for a variety of JavaScript frameworks such as React, Vue and Angular, as well as React Native, can be found here:
  * [Flagsmith Framework Examples](https://github.com/Flagsmith/flagsmith-js-examples/tree/main)


## Installation[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#installation "Direct link to Installation")
### NPM[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#npm "Direct link to NPM")

```


npm i @flagsmith/flagsmith --save  



```

### NPM for React Native[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#npm-for-react-native "Direct link to NPM for React Native")
tip
The React Native SDK shares the exact same implementation of Flagsmith, however it requires an implementation of AsyncStorage to be provided (e.g. @react-native-community/async-storage) in order to utilise analytics and caching. See [here](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#initialisation-options).

```


npm i @flagsmith/react-native --save  



```

## Basic Usage[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#basic-usage "Direct link to Basic Usage")
The SDK is initialised against a single environment within a project on <https://flagsmith.com>, for example the Development or Production environment. You can find your Client-side Environment Key in the Environment settings page.
### Example: Initialising the SDK[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-initialising-the-sdk "Direct link to Example: Initialising the SDK")

```


import flagsmith from '@flagsmith/flagsmith or @flagsmith/react-native'; //Add this line if you're using flagsmith via npm  





  





flagsmith.init({  





 environmentID: '<YOUR_CLIENT_SIDE_ENVIRONMENT_KEY>',  





 // api:"http://localhost:8000/api/v1/" set this if you are self hosting, and point it to your API  





 cacheFlags: true, // stores flags in localStorage cache  





 enableAnalytics: true, // See https://docs.flagsmith.com/flag-analytics/ for more info.  





 onChange: (oldFlags, params) => {  





  //Occurs whenever flags are changed  





  const { isFromServer } = params; //determines if the update came from the server or local cached storage  





  





  //Check for a feature  





  if (flagsmith.hasFeature('my_cool_feature')) {  





   myCoolFeature();  





  }  





  





  //Or, use the value of a feature  





  const bannerSize = flagsmith.getValue('banner_size');  





  





  //Check whether value has changed  





  const bannerSizeOld = oldFlags['banner_size'] && oldFlags['banner_size'].value;  





  if (bannerSize !== bannerSizeOld) {  





   // Do something!  





  }  





 },  





});  



```

info
As of flagsmith 4.0.0, `flagsmith.init` will return a promise resolving with either cache or the latest features or defaults. The promise will reject if there is no cache and an invalid or no API response was received.
### Providing Default Flags[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#providing-default-flags "Direct link to Providing Default Flags")
You can define default flag values when initialising the SDK. This ensures that your application works as intended in the event that it [cannot receive a response from our API](https://docs.flagsmith.com/best-practices/defensive-coding).

```


import flagsmith from '@flagsmith/flagsmith or @flagsmith/react-native'; //Add this line if you're using flagsmith via npm  





  





try {  





    flagsmith.init({  





        environmentID: '<YOUR_CLIENT_SIDE_ENVIRONMENT_KEY>',  





        defaultFlags: {  





            feature_a: { enabled: false},  





            font_size: { enabled: true, value: 12 },  





        }  





        onChange: (oldFlags, params) => {  





            ...  





        },  





    });  





} catch (e) {  





    // if an exception is thrown the default values will be used  





}  



```

### Default Flag Offline Handler[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#default-flag-offline-handler "Direct link to Default Flag Offline Handler")
You can automatically set default flags for your frontend application as part of your CI/CD process by using our [legacy CLI](https://docs.flagsmith.com/integrating-with-flagsmith/legacy-cli) and offline handler in your build pipelines.
The main steps to achieving this are as follows:
  1. Install the [legacy CLI](https://docs.flagsmith.com/integrating-with-flagsmith/legacy-cli) `npm i @flagsmith/cli --save-dev`
  2. Call the CLI as part of npm postinstall to create a `flagsmith.json` file each time you run `npm install`. This can be done by either:
     * Using an environment variable `export FLAGSMITH_ENVIRONMENT=<YOUR_CLIENT_SIDE_ENVIRONMENT_KEY> flagsmith get`
     * Manually specifying your environment key `flagsmith get <YOUR_CLIENT_SIDE_ENVIRONMENT_KEY>`.
  3. In your application, initialise Flagsmith with the resulting JSON. This will set default flags before attempting to use local storage or call the API. `flagsmith.init({environmentID: json.environmentID, state:json})`


A working example of this can be found [here](https://github.com/Flagsmith/flagsmith-cli/tree/main/example). A list of cli commands can be found [here](https://github.com/Flagsmith/flagsmith-cli).
## Identifying users[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#identifying-users "Direct link to Identifying users")
Identifying users allows you to target specific users from the Flagsmith dashboard and configure features and traits. You can call this before or after you initialise the project, calling it after will re-fetch feature flags from the API.
You can identify the users as part of initialising the client or after with the function `flagsmith.identify`.
User features can be managed by navigating to users on <https://flagsmith.com> for your desired project. ![Image](https://docs.flagsmith.com/assets/images/user-features-3b6a115d87f4081a3d3ee04bed2b9e75.png)
### Example: Identifying a user after initialising the client[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-identifying-a-user-after-initialising-the-client "Direct link to Example: Identifying a user after initialising the client")
When you initialise the client without an identity, it will fetch the flags for a given environment (unless you provide `preventFetch:true`).

```


import flagsmith from '@flagsmith/flagsmith';  





  





flagsmith.init({  





 environmentID: '<YOUR_CLIENT_SIDE_ENVIRONMENT_KEY>',  





 onChange: (oldFlags, params) => {  





  //Occurs whenever flags are changed  





  





  const { isFromServer } = params; //determines if the update came from the server or local cached storage  





  





  //Set a trait against the identity  





  flagsmith.setTrait('favourite_colour', 'blue'); //This save the trait against the user, it can be queried with flagsmith.getTrait  





  





  //Check for a feature  





  if (flagsmith.hasFeature('my_power_user_feature')) {  





   myPowerUserFeature();  





  }  





  





  //Check for a trait  





  if (!flagsmith.getTrait('accepted_cookie_policy')) {  





   showCookiePolicy();  





  }  





  





  //Or, use the value of a feature  





  const myPowerUserFeature = flagsmith.getValue('my_power_user_feature');  





  





  //Check whether value has changed  





  const myPowerUserFeatureOld = oldFlags['my_power_user_feature'] && oldFlags['my_power_user_feature'].value;  





  if (myPowerUserFeature !== myPowerUserFeatureOld) {  





   // Do something!  





  }  





 },  





});  





  





/*  





Can be called either after you're done initialising the project or in flagsmith.init with its identity and trait properties  





to prevent flags being fetched twice.  





*/  





flagsmith.identify('flagsmith_sample_user'); //This will create a user in the dashboard if they don't already exist  



```

### Example: Initialising the SDK with a user[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-initialising-the-sdk-with-a-user "Direct link to Example: Initialising the SDK with a user")
Initialising the client with an identity property will retrieve the user's flags instead of the environment defaults. You can also specify traits at this point which could determine the flags that come back based on segment overrides.

```


import flagsmith from '@flagsmith/flagsmith';  





  





flagsmith.init({  





 environmentID: '<YOUR_CLIENT_SIDE_ENVIRONMENT_KEY>',  





 identity: 'flagsmith_sample_user',  





 traits: { age: 21, country: 'England' }, // these will add to the user's existing traits  





 onChange: (oldFlags, params) => {  





  //Occurs whenever flags are changed  





  





  const { isFromServer } = params; //determines if the update came from the server or local cached storage  





  





  //Set a trait against the identity  





  flagsmith.setTrait('favourite_colour', 'blue'); //This save the trait against the user, it can be queried with flagsmith.getTrait  





  





  //Check for a feature  





  if (flagsmith.hasFeature('my_power_user_feature')) {  





   myPowerUserFeature();  





  }  





  





  //Check for a trait  





  if (!flagsmith.getTrait('accepted_cookie_policy')) {  





   showCookiePolicy();  





  }  





  





  //Or, use the value of a feature  





  const myPowerUserFeature = flagsmith.getValue('my_power_user_feature');  





  





  //Check whether value has changed  





  const myPowerUserFeatureOld = oldFlags['my_power_user_feature'] && oldFlags['my_power_user_feature'].value;  





  if (myPowerUserFeature !== myPowerUserFeatureOld) {  





  }  





 },  





});  



```

## API Reference[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#api-reference "Direct link to API Reference")
All function and property types can be seen [here](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts#L35).
### Initialisation options[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#initialisation-options "Direct link to Initialisation options")  
| Property  | Description  | Required  | Default Value  |  
| --- | --- | --- | --- |  
| `environmentID: string`  | Defines which project environment you wish to get flags for. _example ACME project - Staging._  | **YES**  | null  |  
| `onChange?: (previousFlags:IFlags, params:IRetrieveInfo, loadingState:LoadingState)=> void`  | Your callback function for when the flags are retrieved `(previousFlags,{isFromServer:true/false,flagsChanged: true/false, traitsChanged:true/false})=>{...}`  | **YES**  | null  |  
| `onError?: (res:{message:string}) => void`  | Callback function on failure to retrieve flags. `(error)=>{...}`  |   | null  |  
| `realtime?:boolean`  | Whether to listen for [Real Time Flag events](https://docs.flagsmith.com/performance/real-time-flags)  |   | false  |  
| `AsyncStorage?:any`  | Needed in certain frameworks cacheFlags and enableAnalytics options, used to tell the library what implementation of AsyncStorage your app uses, e.g. @react-native-community/async-storage, for web this defaults to an internal implementation.  |   | built in implementation for web, otherwise undefined.  |  
| `cacheFlags?: boolean`  | Any time flags are retrieved they will be cached, flags and identities will then be retrieved from local storage before hitting the API (see cache options). Requires AsyncStorage to be accessible.  |   | null  |  
| `cacheOptions?: \{ttl?:number, skipAPI?:boolean, loadStale?:boolean\}`  | A ttl in ms (default to 0 which means infinite) and option to skip hitting the API in flagsmith.init if there's cache available. Setting `loadStale: true` will still use cached values regardless of skipping the API.  |   | {ttl:0, skipAPI:false, loadStale: false}  |  
| `enableAnalytics?: boolean`  |  [Enable sending flag analytics](https://docs.flagsmith.com/managing-flags/flag-analytics) for getValue and hasFeature evaluations.  |   | false  |  
| `enableLogs?: boolean`  | Enables logging for key Flagsmith events  |   | null  |  
| `defaultFlags?: {flag_name: {enabled: boolean, value: string,number,boolean}}`  | Allows you define default features, these will all be overridden on first retrieval of features.  |   | null  |  
| `preventFetch?: boolean`  | If you want to disable fetching flags and call getFlags later.  |   | false  |  
| `state?: IState`  | Set a predefined state, useful for SSR / isomorphic applications.  |   | false  |  
| `api?: string`  | Use this property to define where you're getting feature flags from, e.g. if you're self hosting.  |   | <https://edge.api.flagsmith.com/api/v1/>  |  
| `eventSourceUrl?: string`  | Use this property to define where you're getting real-time flag update events (server sent events) from, e.g. if you're self hosting.  |   | <https://edge.api.flagsmith.com/api/v1/>  |  
| `identity?: string`  | Specifying an identity will fetch flags for that identity in the initial API call.  | **YES**  | null  |  
| `traits?:Record<string, string or number or boolean>`  | Specifying traits will send the traits for that identity in the initial API call.  | **YES**  | null  |  
### Available Functions[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#available-functions "Direct link to Available Functions")  
| Property  | Description  |  
| --- | --- |  
| `init(initialisationOptions)=> Promise<void>`  | Initialise the sdk against a particular environment  |  
| `hasFeature(key:string)=> boolean`  | Get the value of a particular feature e.g. `flagsmith.hasFeature("powerUserFeature") // true`  |  
| `getValue<T=string|number|boolean|null>(key:string,{ json?:boolean, fallback?:T })=> string|number|boolean`  | Get the value of a particular feature e.g. `flagsmith.getValue("font_size", { fallback: 12 }) // 10`, specifying json:true will automatically parse the value as JSON.  |  
| `getTrait(key:string)=> string|number|boolean`  | Once used with an identified user you can get the value of any trait that is set for them e.g. `flagsmith.getTrait("accepted_cookie_policy")`  |  
| `getAllTraits()=> Record<string,string|number|boolean>`  | Once used with an identified user you can get a key value pair of all traits that are set for them e.g. `flagsmith.getTraits()`  |  
| `getState()=>IState`  | Retrieves the current state of flagsmith, useful in NextJS / isomorphic applications. `flagsmith.getState()`  |  
| `setState(state: IState)=>void`  | Set the current state of flagsmith, [useful in NextJS / isomorphic applications.](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr) e.g. `flagsmith.setState({identity: 'mary@mycompany.com'})`.  |  
| `setTrait(key:string, value:string|number|boolean)=> Promise<IFlags>`  | Once used with an identified user you can set the value of any trait relevant to them e.g. `flagsmith.setTrait("accepted_cookie_policy", true)`  |  
| `setTraits(values:Record<string, string|number|boolean>)=> Promise<IFlags>`  | Set multiple traits e.g. `flagsmith.setTraits({foo:"bar",numericProp:1,boolProp:true})`. Setting a value of null for a trait will remove that trait.  |  
| `incrementTrait(key:string, value:number)=> Promise<IFlags>`  | You can also increment/decrement a particular trait them e.g. `flagsmith.incrementTrait("click_count", 1)`  |  
| `startListening(ticks=1000:number)=>void`  | Poll the api for changes every x milliseconds  |  
| `stopListening()=>void`  | Stop polling the api  |  
| `getFlags()=> Promise<IFlags>`  | Trigger a manual fetch of the environment features, if a user is identified it will fetch their features. Resolves a promise when the flags are updated.  |  
| `getAllFlags()=> <IFlags>`  | Returns the current flags.  |  
| `identify(userId:string, traits?:Record<string, string or number or boolean>)=> Promise<IFlags>`  | Identify as a user, optionally with traits e.g. `{foo:"bar",numericProp:1,boolProp:true}`. This will create a user for your environment in the dashboard if they don't exist, it will also trigger a call to `getFlags()`, resolves a promise when the flags are updated.  |  
| `logout()=>Promise<IFlags>`  | Stop identifying as a user, this will trigger a call to `getFlags()`  |  
## Multiple SDK Instances[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#multiple-sdk-instances "Direct link to Multiple SDK Instances")
[Version 1.5 and above](https://github.com/Flagsmith/flagsmith-js-client/releases/tag/1.5.0) allows you to create multiple instances of the Flagsmith SDK. This may be used when you wish to identify multiple users simultaneously within your app and retain access to getValue, hasFeature etc for each user.
Type:

```


export function createFlagsmithInstance (): IFlagsmith  



```

Usage:

```


import { createFlagsmithInstance } from '@flagsmith/flagsmith';  





const flagsmith = createFlagsmithInstance();  





const flagsmithB = createFlagsmithInstance();  





  





// now you can use flagsmith as before but in its own instance  



```

## Flagsmith Loading State[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#flagsmith-loading-state "Direct link to Flagsmith Loading State")
[Version 3.19 and above](https://github.com/Flagsmith/flagsmith-js-client/releases/tag/3.19.0) allows you to determine the current loading state of the SDK and whether its current data is from default flags, cache or the API. Flagsmith loading state can be accessed via the onChange event and the [`useFlagsmithLoading()`](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/react#useflagsmithloading-api-reference) hook in the React SDK. The expected type of Flagsmith loading state is as follows:

```


export declare enum FlagSource {  





 'NONE' = 'NONE',  





 'DEFAULT_FLAGS' = 'DEFAULT_FLAGS',  





 'CACHE' = 'CACHE',  





 'SERVER' = 'SERVER',  





}  





  





export declare type LoadingState = {  





 error: Error | null; // Current error, resets on next attempt to fetch flags  





 isFetching: bool; // Whether there is a current request to fetch server flags  





 isLoading: bool; // Whether any flag data exists  





 source: FlagSource; //Indicates freshness of flags  





};  



```

## JSON Feature Values[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#json-feature-values "Direct link to JSON Feature Values")
The Flagsmith JavaScript client supports JSON remote config / feature values. When calling `flagsmith.getValue`, specifying `json:true` will attempt to parse the feature value as JSON, it will fallback to `fallback` failing to parse it.

```


const json = flagsmith.getValue('json_value', {  





 json: true,  





 fallback: { foo: null, bar: null },  





});  



```

## TypeScript Support[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#typescript-support "Direct link to TypeScript Support")
Flagsmith has full TypeScript support for its JavaScript clients, you can find our main type definition file [here](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts#L35). You can also enforce type safety of feature and trait names using generics:
Given that we type our flags and traits:

```


type FlagOptions = 'font_size' | 'hero';  





type TraitOptions = 'example_trait';  



```

We can now enforce these types:

```


// enforces you passing the correct key to flagsmith.getValue(flag:FlagOptions), flagsmith.getTrait(trait:TraitOptions)  





import flagsmith from '@flagsmith/flagsmith';  





const typedFlagsmith = flagsmith as IFlagsmith<FlagOptions, TraitOptions>;  





  





// Similarly for the useFlagsmith hook is typed with useFlagsmith(flags:FlagOptions[],traits:TraitOptions[])  





const flagsmith = useFlagsmith<FlagOptions, TraitOptions>(); // enforces flagsmith.getValue()  





  





// for useFlags this will ensure you only can pass correct keys also  





const flags = useFlags<FlagOptions, TraitOptions>(['font_size'], ['example_trait']);  





  





// for getting JSON values this will type the return  





const json = flagsmith.getValue<{ foo: string | null; bar: string | null }>('json_value', {  





 json: true,  





 fallback: { foo: null, bar: null },  





});  





console.log(json.foo); // typed as {foo: string|null, bar: string|null}  





  





// If a type is not specified for getValue it will asume it from the type of fallback. In this case, a number.  





const font_size = flagsmith.getValue('font_size', { fallback: 12 });  



```

## Datadog RUM JavaScript SDK Integration[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#datadog-rum-javascript-sdk-integration "Direct link to Datadog RUM JavaScript SDK Integration")
The Flagsmith JavaScript SDK can be configured so that feature enabled state and remote config can be stored as [Datadog RUM feature flags](https://docs.datadoghq.com/real_user_monitoring/guide/setup-feature-flag-data-collection/?tab=npm#analyze-your-feature-flag-performance-in-rum) and user traits can be stored as [Datadog user session properties](https://docs.datadoghq.com/real_user_monitoring/browser/modifying_data_and_context/?tab=npm#addoverride-user-session-property). The integration requires an initialised Datadog `datadogRum` client.
### Step 1: Initialise your Datadog RUM SDK with the feature_flags experimental feature[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-1-initialise-your-datadog-rum-sdk-with-the-feature_flags-experimental-feature "Direct link to Step 1: Initialise your Datadog RUM SDK with the feature_flags experimental feature")
To start collecting feature flag data, initialize the Datadog RUM SDK and configure the enableExperimentalFeatures initialization parameter with ["feature_flags"].

```


import { datadogRum } from '@datadog/browser-rum';  





  





// Initialize Datadog Browser SDK  





datadogRum.init({  





    enableExperimentalFeatures: ["feature_flags"],  





    ...  





});  



```

### Step 2: Initialise the Flagsmith SDK with configuring[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-2-initialise-the-flagsmith-sdk-with-configuring "Direct link to Step 2: Initialise the Flagsmith SDK with configuring")
Initialise the Flagsmith SDK with the datadogRum option. Optionally, you can configure the client so that Flagsmith traits are sent to Datadog via ``datadogRum.setUser()````.

```


import { datadogRum } from '@datadog/browser-rum';  





...  





// Initialize the Flagsmith SDK  





flagsmith.init({  





    datadogRum: {  





        client: datadogRum,  





        trackTraits: true,  





    },  





    ...  





})  



```

### Step 3: What happens next[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-3-what-happens-next "Direct link to Step 3: What happens next")
  * Whenever flag values are _evaluated_ in your code, they will be sent to Datadog as user events.
  * If the option to send Traits is enabled, the Trait key/value pairs will be sent to Datadog when the SDK receives its Flags.


This will track remote config and feature enabled states as feature flags in the following format

```


flagsmith_value_<FEATURE_NAME> // remote config  





flagsmith_enabled_<FEATURE_NAME> // enabled state  



```

Additionally, the integration will also store Flagsmith traits against the Datadog user in the following format:

```


flagsmith_trait_<FEATURE_NAME> // remote config  



```

You can find an example of this integration [here](https://github.com/Flagsmith/flagsmith-js-examples/blob/main/datadog-realtime-user-monitoring/src/index.tsx).
## Dynatrace JavaScript SDK Integration[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#dynatrace-javascript-sdk-integration "Direct link to Dynatrace JavaScript SDK Integration")
The Flagsmith JavaScript SDK can be configured so that feature enabled state, remote config and user traits can be stored as Dynatrace session properties. The integration requires a configured Dynatrace `dtrum` object that is already set up.
### Step 1: Pass `enableDynatrace` into `flagsmith.init()`[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-1-pass-enabledynatrace-into-flagsmithinit "Direct link to step-1-pass-enabledynatrace-into-flagsmithinit")
In order to configure the JavaScript SDK, you need to pass in an instance of [dtrum](https://www.dynatrace.com/support/help/how-to-use-dynatrace/real-user-monitoring/basic-concepts/js-tag-api).

```


// Initialize the Flagsmith SDK  





flagsmith.init({  





 //...Initialisation properties,  





 enableDynatrace: true,  





});  



```

When setting `enableDynatrace` to true `flagsmith.init`, Flagsmith will send session properties corresponding to flag enabled state, flag values and user traits via [dtrum.sendSessionProperties()](https://www.dynatrace.com/support/doc/javascriptapi/interfaces/dtrum_types.DtrumApi.html#sendSessionProperties)
  * flag enabled state sends as a **shortString** as `true` or `false` with the prefix `flagsmith_enabled_`
    * example: `flagsmith_enabled_hero: "true"`
  * Remote config values sends as value with the prefix flagsmith _value_ , this value will be a **javaDouble** for numeric values and a **shortString** for any other.
    * example: `flagsmith_value_font_size: 21`, `flagsmith_value_hero_colour: "blue"`
  * Remote config values sends as value with the prefix flagsmith _value_ , this value will be a **javaDouble** for numeric values and a **shortString** for any other.
    * example: `flagsmith_trait_age: 21`, `flagsmith_trait_favourite_colour: "blue"`


### Step 2: Add the session properties to your Dynatrace application settings[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-2-add-the-session-properties-to-your-dynatrace-application-settings "Direct link to Step 2: Add the session properties to your Dynatrace application settings")
[As with any other Dynatrace session properties](https://www.dynatrace.com/support/help/how-to-use-dynatrace/real-user-monitoring/setup-and-configuration/web-applications/additional-configuration/define-user-action-and-session-properties), you need to also define session properties within the RUM application settings.
You can also add these properties via the [Dynatrace API](https://www.dynatrace.com/support/help/dynatrace-api/configuration-api/rum/mobile-custom-app-configuration/user-action-and-session-properties/post-property).
### Dynatrace Screenshots[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#dynatrace-screenshots "Direct link to Dynatrace Screenshots")
Defining Dynatrace Properties:
![Image](https://docs.flagsmith.com/assets/images/dynatrace_1-c2605fa93d64d4be08aebca594c14260.png)
Defining a Flagsmith and Dynatrace Property:
![Image](https://docs.flagsmith.com/assets/images/dynatrace_2-d287044185394b73ce0d33e91b7d79a4.png)
Filtering on a Flagsmith Flag:
![Image](https://docs.flagsmith.com/assets/images/dynatrace_3-c1093ee85c54b05c6eea96bfb7bc7fdc.png)
## FAQs[​](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#faqs "Direct link to FAQs")
**How do I call`identify` , `setTraits` etc alongside `init`?**
  * `init` should be called once in your application, we recommend you call `init` before any other flagsmith call.
  * `init` retrieves flags by default, you can turn this off with the `preventFetch` option to `init`. This is useful for when you know you're identifying a user straight after.


**When does onChange callback?**
`onChange` calls when flags are fetched this can be a result of:
  * init
  * setTrait
  * incrementTrait
  * getFlags
  * identify
  * flags evaluated by local storage


Using onChange is best used in combination with your application's state management e.g. onChange triggering an action to re-evaluate flags with `hasFeature` and `getValue`.
However, if this does not fit in with your development pattern, all the above flagsmith functions return a promise that resolves when fresh flags have been retrieved.
For example by doing the following:

```


await flagsmith.setTrait('age', 21);  





const hasFeature = flagsmith.hasFeature('my_feature');  



```

On change calls back with information telling you what has changed, you can use this to prevent any unnecessary re-renders.

```


onChange(oldFlags, {  





 isFromServer: true, // flags have come from the server or local storage  





 flagsChanged: string[] | null,  





 traitsChanged: string[] | null,  





}, loadingState)  



```

info
Prior to `flagsmith 4.0.0`, flagsChanged and traitsChanged returned a boolean.
**How does caching flags work?**
If the `cacheFlags` is set to true on `init`, the SDK will cache flag evaluations in local async storage. Upon reloading the browser, an onChange event will be fired immediately with the local storage flags. The flow for this is as follows
  1. `init` is called
  2. if `cacheFlags` is enabled, local storage checks for any stored flags and traits.
  3. if flags have been found in local storage, `onChange` is triggered with the stored flags.
  4. at the same time, fresh flags will be retrieved which will result in another `onChange` callback.
  5. whenever flags have been retrieved local storage will be updated.


By default, these flags will be persisted indefinitely, you can clear this by removing `"FLAGSMITH_DB_$ENVIRONMENT_ID"` from `localStorage`.
**Why am I seeing`ReferenceError: XMLHttpRequest is not defined`?**
The Flagsmith JavaScript client uses the [fetch](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch) API to handle REST calls. Some frameworks such as Manifest and Nuxt do not support this out of the box.
In order to resolve this issue, you can provide a custom fetch implementation to the Flagsmith SDK. An example of this can be found [here](https://github.com/Flagsmith/flagsmith-js-examples/blob/main/nuxt/plugins/flagsmith-plugin.ts#L9).
[Previous iOS / Swift](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/ios)[Next Next.js and SSR](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/nextjs-and-ssr)
  * [Installation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#installation)
    * [NPM](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#npm)
    * [NPM for React Native](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#npm-for-react-native)
  * [Basic Usage](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#basic-usage)
    * [Example: Initialising the SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-initialising-the-sdk)
    * [Providing Default Flags](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#providing-default-flags)
    * [Default Flag Offline Handler](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#default-flag-offline-handler)
  * [Identifying users](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#identifying-users)
    * [Example: Identifying a user after initialising the client](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-identifying-a-user-after-initialising-the-client)
    * [Example: Initialising the SDK with a user](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#example-initialising-the-sdk-with-a-user)
  * [API Reference](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#api-reference)
    * [Initialisation options](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#initialisation-options)
    * [Available Functions](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#available-functions)
  * [Multiple SDK Instances](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#multiple-sdk-instances)
  * [Flagsmith Loading State](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#flagsmith-loading-state)
  * [JSON Feature Values](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#json-feature-values)
  * [TypeScript Support](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#typescript-support)
  * [Datadog RUM JavaScript SDK Integration](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#datadog-rum-javascript-sdk-integration)
    * [Step 1: Initialise your Datadog RUM SDK with the feature_flags experimental feature](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-1-initialise-your-datadog-rum-sdk-with-the-feature_flags-experimental-feature)
    * [Step 2: Initialise the Flagsmith SDK with configuring](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-2-initialise-the-flagsmith-sdk-with-configuring)
    * [Step 3: What happens next](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-3-what-happens-next)
  * [Dynatrace JavaScript SDK Integration](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#dynatrace-javascript-sdk-integration)
    * [Step 1: Pass `enableDynatrace` into `flagsmith.init()`](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-1-pass-enabledynatrace-into-flagsmithinit)
    * [Step 2: Add the session properties to your Dynatrace application settings](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#step-2-add-the-session-properties-to-your-dynatrace-application-settings)
    * [Dynatrace Screenshots](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#dynatrace-screenshots)
  * [FAQs](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript#faqs)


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