<!-- Source: https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators -->

[Skip to main content](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#__docusaurus_skipToContent_fallback)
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
      * [Segment Rule Operators](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators)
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
  * [Segments](https://docs.flagsmith.com/flagsmith-concepts/segments/)
  * Segment Rule Operators


On this page
# Segment Rule Operators
Segment rule operators in Flagsmith allow you to define how trait values are compared when evaluating segment membership. Note that all operators are case-sensitive.  
| Name  | Description  |  
| --- | --- |  
| `Exactly Matches (=)`  | Trait value is equal to the rule value  |  
| `Does not match (!=)`  | Trait value is not equal to the rule value  |  
| `% Split`  | Identity is in the percentage bucket. [Learn more](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators?operators=percent#operator-details)  |  
| `>`  | Trait value is greater than the rule value  |  
| `>=`  | Trait value is greater than or equal to the rule value  |  
| `<`  | Trait value is less than the rule value  |  
| `<=`  | Trait value is less than or equal to the rule value  |  
| `In`  | Trait value is equal to any element in a comma-separated list (case-sensitive). [Learn more](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators?operators=in#operator-details)  |  
| `Contains`  | Rule value is a substring of the trait value  |  
| `Does not contain`  | Rule value is not a substring of the trait value  |  
| `Matches regex`  | Trait value matches the given regular expression. [Learn more](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators?operators=regex#operator-details)  |  
| `Is set`  | Trait value is set for the given identity and trait key  |  
| `Is not set`  | Trait value is not set for the given identity and trait key  |  
| `SemVer`  | Trait value is compared against the rule value according to [Semantic Versioning](https://semver.org/). [Learn more](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators?operators=semver#operator-details)  |  
### Operator details[​](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#operator-details "Direct link to Operator details")
  * In
  * SemVer
  * Percentage Split
  * Modulo
  * Matches regex


The `In` operator enables you to match a trait value against a comma-separated list of values. For example, the segment rule value might read `21,682,8345`. This would match against a trait value of `682` but not against a trait value of `683` or `834`.
The `In` operator can be useful for building segments that represent a specific set of tenants in your application. For example, you could create a segment with the following rule: `tenant_id In tenant_1,tenant_2,tenant_3`
[SemVer](https://semver.org/) operators compare semantic version values. Consider the following segment rule:
`version` `SemVer >=` `4.2.52`
This segment would include all users that have a `version` trait set to `4.2.52` or greater. For example, any of the following `version` values would match:
  * `4.2.53`
  * `4.10.0`
  * `5.0.0`


Versions are compared as defined by the [Semantic Versioning specification](https://semver.org/#spec-item-11).
Percentage Split is the only operator that does not require a trait. You can use it to drive [A/B tests](https://docs.flagsmith.com/experimentation-ab-testing) and [staged feature rollouts](https://docs.flagsmith.com/managing-flags/rollout/rollout-by-percentage).
Percentage Split deterministically assigns a "bucket" to each identity solely based on its ID and not any traits, meaning that Segment overrides that use Percentage Split will always result in the same feature value for a given identity.
If you create a segment with a single percentage split rule, identities who are members of that split when the split value is set to, say, 10% will be guaranteed to also be in that split if it is changed to a value higher than 10%.
If the percentage split is reduced in value, some identities will be removed from that percentage split to maintain the balance. The algorithm is fairly simple and good to understand – it is [described here](https://docs.flagsmith.com/managing-flags/rollout/rollout-by-percentage#how-it-works).
This operator performs a [modulo operation](https://en.wikipedia.org/wiki/Modulo_operation), which returns the remainder of dividing a numeric trait value by a given divisor. The operator accepts rule value in the format `divisor|remainder`. For example:
`user_id` `%` `2|0`
This segment will include all identities having a `user_id` trait that is divisible by 2, i.e. even numbers. This is equivalent to the following expression in many programming languages:
`user_id % 2 == 0`
The `Matches regex` operator compares a trait value against a regular expression. For example, the following rule includes every identity whose `email` trait is an address at `example.com`:
`email` `Matches regex` `^[^@]+@example\.com$`
The pattern is matched from the start of the trait value, but it doesn't have to cover the whole value. For example, `prod` matches `production`, while `@example\.com$` does not match `jane@example.com` because the value doesn't start with `@`. To match the whole trait value, start the pattern with `^` and end it with `$`.
Use syntax that every SDK supports: character classes, groups, alternation (`|`) and quantifiers. Lookarounds such as `(?=...)` and backreferences are not supported by the Go and Rust SDKs. Matching is case-sensitive, and inline flags such as `(?i)` don't work in every SDK, so use a character class such as `[Pp]rod` when either case should match.
Some common patterns:  
| Use case  | Rule value  | Matches  | Does not match  |  
| --- | --- | --- | --- |  
| Email domain  | `^[^@]+@example\.com$`  | `jane@example.com`  |  `jane@example.com.au`, `jane@sub.example.com`  |  
| Environment prefix  | `^(prod|uat|dev)-.+$`  |  `prod-api`, `dev-web`  |  `staging-api`, `myprod-api`  |  
| Fixed-format ID  | `^user-[0-9]{4}$`  |  `user-0001`, `user-1234`  |  `user-12345`, `xuser-1234`  |  
| Team prefix  | `^team-(alpha|beta|gamma)-.+$`  | `team-alpha-checkout`  |  `team-delta-checkout`, `team-alpha`  |  
To match a trait against a fixed list of exact values, the [`In`](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators?operators=in#operator-details) operator is simpler.
To enforce a naming convention for features with a regular expression, see [Enforcing naming conventions](https://docs.flagsmith.com/best-practices/naming-conventions#enforcing-naming-conventions).
### Minimum SDK versions for local evaluation mode[​](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#minimum-sdk-versions-for-local-evaluation-mode "Direct link to Minimum SDK versions for local evaluation mode")
When running in local evaluation mode, SDK clients evaluate segment rules locally, which means they must be updated to support the latest operators.
If an SDK client tries to evaluate a segment rule that has an unrecognised operator or context value, that rule will silently evaluate to `false`. The table below lists the minimum required SDK version required by each operator or a context value:  
|   | Modulo Operator  | In Operator  | Environment Name context value  | Identifier context value  |  
| --- | --- | --- | --- | --- |  
| Python  | 2.3.0  | 3.3.0  | 5.0.3  | 5.0.3  |  
| Java  | 5.1.0  | 7.1.0  | 8.0.0  | 8.0.0  |  
| .NET  | 4.2.0  | 5.0.0  | 9.0.0  | 9.0.0  |  
| Node.js  | 2.4.0  | 2.5.0  | 7.0.2  | 7.0.2  |  
| Ruby  | 3.1.0  | 3.2.0  | 5.0.0  | 5.0.0  |  
| PHP  | 3.1.0  | 4.1.0  | 5.0.0  | 5.0.0  |  
| Go  | 2.2.0  | 3.1.0  | 5.0.0  | 5.0.0  |  
| Rust  | 0.2.0  | 1.3.0  | 2.1.0  | 2.1.0  |  
| Elixir  | 1.1.0  | 2.0.0  | N/A  | N/A  |  
## Limits[​](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#limits "Direct link to Limits")
These are the default limits for segments and rules:
  * 500 segments per project
  * 2000 segment overrides per environment
  * 100 rules per segment override
  * 1000 bytes per segment rule value


See the [documentation on System Limits](https://docs.flagsmith.com/administration-and-security/governance-and-compliance/system-limits) for more details.
## Custom fields[​](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#custom-fields "Direct link to Custom fields")
Optional or required custom fields can be defined when creating or updating segments. [Learn more](https://docs.flagsmith.com/administration-and-security/governance-and-compliance/custom-fields)
[Previous Segments](https://docs.flagsmith.com/flagsmith-concepts/segments/)[Next Basic Flag Management](https://docs.flagsmith.com/managing-flags/core-management)
  * [Operator details](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#operator-details)
  * [Minimum SDK versions for local evaluation mode](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#minimum-sdk-versions-for-local-evaluation-mode)
  * [Limits](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#limits)
  * [Custom fields](https://docs.flagsmith.com/flagsmith-concepts/segments/segment-rule-operators#custom-fields)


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