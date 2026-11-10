<!-- Source: https://docs.flagsmith.com/project-and-community/development -->

[Skip to main content](https://docs.flagsmith.com/project-and-community/development#__docusaurus_skipToContent_fallback)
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
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
    * [Contributing Guide](https://docs.flagsmith.com/project-and-community/contributing)
    * [Developer Guides](https://docs.flagsmith.com/project-and-community/development)
    * [Release Notes](https://docs.flagsmith.com/project-and-community/release-notes)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Project & Community
  * Developer Guides


On this page
# Developer Guides
## Flagsmith API[​](https://docs.flagsmith.com/project-and-community/development#flagsmith-api "Direct link to Flagsmith API")
### Local development[​](https://docs.flagsmith.com/project-and-community/development#local-development "Direct link to Local development")
The project assumes the following tools installed:
  * [uv](https://github.com/astral-sh/uv)
  * [GNU Make](https://www.gnu.org/software/make/)
  * [Docker](https://www.docker.com/) — or compatible software such as [OrbStack](https://orbstack.dev/) or [Podman](https://podman.io/).


To install dev dependencies, run `make install opts='--extra dev'`. Only Flagsmith maintainers can run `uv lock` due to private dependencies.
To run linters, run `make lint`.
To run tests, run `make test`. This runs tests in parallel across your cores via xdist.
To run a subset of tests or an individual test, run `make test opts='<pytest args>'`. This disables xdist by default; add `-n auto` to pytest args to override.
To measure coverage, run `make test-coverage`.
Tests run against `test-db`, a separate PostgreSQL service that keeps its data in RAM. In general, you should not need `--reuse-db`, but it is supported.
To prepare a dev database, run `make docker-up django-migrate`.
To bring up a dev server, run `make serve`, or `make serve-with-task-processor` to run the Task processor alongside the server.
### Code guidelines: testing[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-testing "Direct link to Code guidelines: testing")
The required diff test coverage for our backend PRs is 100%. This policy gives us more confidence to ship, helps us to find bugs earlier, and promotes the test-driven development (TDD) approach. We encourage you to add new tests, and modify existing ones, ahead of writing the code.
This codebase includes two kinds of tests:
  * Black box API tests in `tests/integration` directory. Ideally, these are intended to only invoke API endpoints, and verify their output.
  * Tests for individual modules, classes and functions in `tests/unit` directory.


We avoid class-based tests. To manage test lifecycle and dependencies, we rely on Pytest features such as fixtures, markers, parametrisation, and hooks. Read `conftest.py` for commonly used fixtures.
We enforce the `test_{subject}__{condition}__{expected outcome}` template for test names, e.g. `test_get_version__valid_file_contents__returns_version_number`.
We use the Given When Then structure in all our tests.
### Code guidelines: metrics[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-metrics "Direct link to Code guidelines: metrics")
The Flagsmith backend exports Prometheus metrics. When planning a feature, consider which metrics should cover it — counters for domain events, histograms for latency or sizes, gauges for cardinalities. See [documentation for existing metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics). Metrics code is hosted in `metrics.py` modules.
Name metrics `flagsmith_{domain}_{entity}_{unit}` and give them a comprehensive description.
### Code guidelines: logs[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-logs "Direct link to Code guidelines: logs")
We use structured logging to mark up interesting operational and product events. Events emitted via structlog also flow through an OpenTelemetry pipeline and may be routed to a CDP or a data warehouse for product analytics.
When planning a feature, decide which moments deserve an event: things a product manager would ask about (an integration set up, a workflow committed, an import completed), or that a future oncall engineer would need to debug an incident. One well-shaped event per moment beats a wall of free-form `logging.info` calls.

```


import structlog  





  





# Use logger name as the event domain:  





logger = structlog.get_logger("workflows")  





  





# This will produce a `workflows.change_request.committed` OTLP log event  





# with the following attributes:  





#   - organisation.id  





#   - environment.id  





#   - feature_states.count  





logger.info(  





    "change_request.committed",  





    organisation__id=environment.project.organisation_id,  





    environment__id=environment.id,  





    feature_states__count=change_request.feature_states.count(),  





)  



```

In your tests, verify your logs with the `caplog` fixture:

```


from pytest_structlog import StructuredLogCapture  





  





  





def test_my_view__success__logs_expected(  





    log: StructuredLogCapture,  





) -> None:  





    # Given / When  





    ...  





  





    # Then  





    assert log.events == [  





        {  





            "level": "info",  





            "event": "action.succeeded",  





            "organisation__id": organisation.id,  





        }  





    ]  



```

Conventions:
  * Logger name is the domain namespace — typically the app or package (`workflows`, `code_references`, `feature_health`).
  * Event name is `entity.action` in snake_case (`scan.created`, `change_request.committed`). Do not repeat the logger name in the event, i.e `get_logger("saml")` with `"saml.configuration.created"` is redundant.
  * Use double underscore to namespace event attributes, i.e. `namespace__property` will be emitted as `namespace.property`. Include the IDs of the entities the event is about (`organisation__id`, `project__id`, `environment__id`, `feature__id`) so events can be correlated with each other.
  * Bind shared context once with `logger.bind(...)` rather than repeating attributes at every call site.
  * Avoid PII — identify users and organisations by ID.


For errors, use `logger.exception(...)` or pass `exc_info=exc`, and keep the event name actionable (`import.failed`, not `error`).
### Code guidelines: feature flags (Flagsmith on Flagsmith)[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-feature-flags-flagsmith-on-flagsmith "Direct link to Code guidelines: feature flags \(Flagsmith on Flagsmith\)")
To gate and gradually roll out features in the backend, we use the [OpenFeature](https://openfeature.dev/) SDK with a Flagsmith provider running in local evaluation mode:

```


from integrations.flagsmith.client import get_openfeature_client  





  





client = get_openfeature_client()  





ai_enabled = client.get_boolean_value(  





    "ai",  





    default_value=False,  





    evaluation_context=organisation.openfeature_evaluation_context,  





)  



```

Organisations expose an `openfeature_evaluation_context` property carrying common traits — use it for org-scoped targeting. For other subjects, build an `EvaluationContext` with a stable `targeting_key` and the attributes your targeting rules need.
One project serves both this API and the dashboard, and the two identify differently. The API evaluates per organisation: targeting key `org.<id>`, with `organisation.id`, `organisation.name` and `subscription.plan`. The dashboard evaluates per user: targeting key `<user.id>`, with `email`, `organisation.id` and `organisation.name` for the user's current organisation, and `organisations` listing every organisation they belong to. That leads to three conventions:
  * Mark a flag only this API reads as server-key-only, so it is never served to a browser, and tag it `api`.
  * Target `organisation.id` for gradual rollout, not `email` or `$.identity.key`. Only `organisation.id` means the same thing on both sides, and a percentage split keyed on anything else buckets users rather than organisations.
  * Target `organisation.id` or `organisation.name` for a flag both sides read; avoid using `organisations`.


Add your feature as early as possible to the Flagsmith on Flagsmith project. You can use [the Flagsmith CLI](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) to integrate Flagsmith in your development flow.
Self-hosted installations evaluate against the offline defaults in `integrations/flagsmith/data/environment.json`, so a flag that is missing from it falls back to the default value at its call site. That document holds only the flags tagged `api`, so tag yours or it will not reach self-hosted installations.
To refresh it, run `make update-flagsmith-environment`. This needs the [Flagsmith CLI](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) and a Management API credential — a browser login via `flagsmith login` is enough. The `update-flagsmith-environment` workflow runs the same target daily and opens a pull request, so dispatching it is the alternative to running it yourself.
### Code guidelines: migrations[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-migrations "Direct link to Code guidelines: migrations")
To auto-generate migrations for your new code, run `make docker-up django-make-migrations`.
The prompt will ask you for a name and not generate one; we avoid auto-generated migration names.
Squash newly added migrations whenever you can.
### Code guidelines: typing[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-typing "Direct link to Code guidelines: typing")
This codebase, including tests, is fully type-checked by Mypy in strict mode. Resolving existing `# type: ignore` comments is always welcome. If you happen to bring a new `# type: ignore` comment, please document the reason, and consider fixing a small number of adjacent `# type: ignore` comments, if possible and appropriate for the scope of your task.
To run a full type check, run `make typecheck`.
### Code guidelines: design and architecture[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines-design-and-architecture "Direct link to Code guidelines: design and architecture")
Core API consists of Django apps with usual Django submodules like:
  * `apps.py`
  * `middleware.py`
  * `models.py`
  * `serializers.py`
  * `views.py`
  * `urls.py`


We tend to add our own layers in the following modules:
  * `constants.py` for app-wide constant variables.
  * `dataclasses.py` for dataclass definitions, typically used for internal data transfer objects (DTOs).
  * `mappers.py` for data mapping logic unrelated to API requests and responses.
  * `services.py` for encapsulated business logic. Our goal with this layer is to make the views, models and serialisers leaner, so that the business logic is more clearly defined and easier to compose.
  * `tasks.py` for defining asynchronous and recurring tasks.
  * `types.py` for custom type definitions, including typed dicts.


## Flagsmith Frontend[​](https://docs.flagsmith.com/project-and-community/development#flagsmith-frontend "Direct link to Flagsmith Frontend")
### Docker-based development[​](https://docs.flagsmith.com/project-and-community/development#docker-based-development "Direct link to Docker-based development")
To bring up the API and database via Docker Compose:

```


curl -o docker-compose.yml https://raw.githubusercontent.com/Flagsmith/flagsmith/main/docker-compose.yml  





docker-compose -f docker-compose.yml up  



```

Once the containers are up, open <http://localhost:8000>. On a fresh install, the dashboard walks you through creating your admin account and your first organisation.
### Local development[​](https://docs.flagsmith.com/project-and-community/development#local-development "Direct link to Local development")
The project assumes the following tools installed:
  * [Node.js](https://nodejs.org/) version 24.x
  * [npm](https://www.npmjs.com/) version 11.x (11.10 or later, as bundled with Node 24)


To install dependencies, run `npm install`.
The API must be running on localhost:8000 (either via Docker or `make serve` in `../api`).
To bring up a dev server, run `ENV=local npm run dev`.
To run linters, run `npm run lint` (or `npm run lint:fix` to auto-fix).
To run type checking, run `npm run typecheck`.
### Environment configuration[​](https://docs.flagsmith.com/project-and-community/development#environment-configuration "Direct link to Environment configuration")
Environment configuration is defined in `project_*.js` files (`common/project.js` for defaults, `env/project_*.js` for staging/prod/selfhosted), selected at build time based on the target environment. All configs support runtime overrides via `globalThis.projectOverrides`, allowing deployment-time customisation without rebuilding.
The `bin/env.js` script copies the appropriate `env/project_${ENV}.js` to `common/project.js`:
  * `npm run dev` → copies `project_dev.js` (staging API)
  * `ENV=local npm run dev` → copies `project_local.js` (localhost)
  * `ENV=prod npm run bundle` → copies `project_prod.js` (production)


For a full list of frontend environment variables, see the [Flagsmith documentation](https://docs.flagsmith.com/deployment/hosting/locally-frontend#environment-variables).
### Code guidelines[​](https://docs.flagsmith.com/project-and-community/development#code-guidelines "Direct link to Code guidelines")
#### Testing[​](https://docs.flagsmith.com/project-and-community/development#testing "Direct link to Testing")
**Unit tests** use Jest and are located in `__tests__/` directories next to source files.
To run unit tests, run `npm run test:unit`.
To run a specific test file: `npm run test:unit -- --testPathPatterns={filename}`
**E2E tests** use TestCafe and are located in the `e2e/` directory.
To run E2E tests (requires the API running on localhost:8000), run `npm run test`.
#### Typing[​](https://docs.flagsmith.com/project-and-community/development#typing "Direct link to Typing")
This codebase uses TypeScript. Run `npm run typecheck` to check for type errors.
We encourage adding types to new code and improving types in existing code when working nearby.
#### Design and architecture[​](https://docs.flagsmith.com/project-and-community/development#design-and-architecture "Direct link to Design and architecture")
The frontend is organised into:
  * `common/` - Shared code (Redux store, RTK Query services, types, utilities)
  * `web/components/` - React components
  * `web/components/pages/` - Page-level components


State management uses Redux Toolkit with RTK Query for API calls. Services are defined in `common/services/`.
API types are centralised in:
  * `common/types/requests.ts` - Request types
  * `common/types/responses.ts` - Response types


For AI-assisted development, see [CLAUDE.md](https://github.com/Flagsmith/flagsmith/blob/main/frontend/CLAUDE.md).
### E2E Testing[​](https://docs.flagsmith.com/project-and-community/development#e2e-testing "Direct link to E2E Testing")
E2E tests use Playwright with Firefox and include videos, traces, and HTML reports for debugging.
#### Prerequisites[​](https://docs.flagsmith.com/project-and-community/development#prerequisites "Direct link to Prerequisites")
  1. Docker running with Flagsmith services: `docker compose up -d`
  2. Environment variables in `docker-compose.yml`:

```


E2E_TEST_AUTH_TOKEN: 'some-token'  





ENABLE_FE_E2E: 'true'  



```

  3. Matching token in `frontend/.env`:

```


E2E_TEST_TOKEN_DEV=some-token  



```



#### Running Tests[​](https://docs.flagsmith.com/project-and-community/development#running-tests "Direct link to Running Tests")

```


# Run all tests (builds bundle automatically)  





npm run test  





  





# Run with Playwright UI (for debugging - build bundle first)  





npm run bundle  





npm run test:dev  





  





# Run specific test file  





npm run test -- tests/flag-tests.pw.ts  





  





# Run only OSS tests  





npm run test -- --grep @oss  





  





# Run only Enterprise tests  





npm run test -- --grep @enterprise  



```

#### Environment Variables[​](https://docs.flagsmith.com/project-and-community/development#environment-variables "Direct link to Environment Variables")  
| Variable  | Description  |  
| --- | --- |  
| `SKIP_BUNDLE=1`  | Skip webpack build for faster iteration  |  
| `E2E_CONCURRENCY=N`  | Number of parallel workers (default: 20, use 1 for debugging)  |  
| `E2E_RETRIES=0`  | Fail-fast mode - stop on first failure  |  
| `E2E_REPEAT=N`  | Run tests N additional times after passing to detect flakiness  |  
#### Examples[​](https://docs.flagsmith.com/project-and-community/development#examples "Direct link to Examples")

```


# Fast iteration (skip bundle, fail on first error)  





E2E_RETRIES=0 SKIP_BUNDLE=1 npm run test -- tests/flag-tests.pw.ts  





  





# Check for flaky tests (run 5 extra times after passing)  





E2E_REPEAT=5 npm run test -- tests/flag-tests.pw.ts  





  





# Debug with low concurrency  





E2E_RETRIES=0 SKIP_BUNDLE=1 E2E_CONCURRENCY=1 npm run test -- tests/flag-tests.pw.ts  



```

#### Test Results[​](https://docs.flagsmith.com/project-and-community/development#test-results "Direct link to Test Results")
  * **HTML Report** : `e2e/playwright-report/` - Interactive dashboard with search/filter
  * **Test Artifacts** : `e2e/test-results/` - Contains for each failed test:
    * `error-context.md` - DOM snapshot at failure point
    * `trace.zip` - Interactive trace viewer
    * Screenshots and videos


#### Visual Regression[​](https://docs.flagsmith.com/project-and-community/development#visual-regression "Direct link to Visual Regression")
Visual regression screenshots are captured during E2E tests via `visualSnapshot()` calls. They are a no-op unless `VISUAL_REGRESSION=1` is set. Comparison runs as a separate step after all E2E retries complete, so flaky tests don't affect the report.
##### Local development[​](https://docs.flagsmith.com/project-and-community/development#local-development-1 "Direct link to Local development")
To check for visual regressions locally, capture baselines from main on your machine then compare against your branch. Both runs use the same OS and browser, so diffs reflect actual style changes.

```


# 1. Capture baselines from main (stashes changes, checks out main, runs E2E, switches back)  





npm run test:visual:baselines  





  





# 2. Run E2E tests on your branch with screenshot capture  





VISUAL_REGRESSION=1 npm run test  





  





# 3. Compare screenshots against baselines (generates Playwright report with diffs)  





npm run test:visual:compare  





  





# 4. Open the report  





npm run test:visual:report  



```

##### CI[​](https://docs.flagsmith.com/project-and-community/development#ci "Direct link to CI")
Visual diffs never fail CI — they are reported via PR comment and the Playwright HTML report.
Screenshots are saved to `e2e/visual-regression-screenshots/`, baselines to `e2e/visual-regression-snapshots/` (both git-ignored). In CI, the main branch uploads screenshots as baseline artifacts, and PRs download them for comparison.  
| Variable  | Description  |  
| --- | --- |  
| `VISUAL_REGRESSION=1`  | Enable screenshot capture during E2E tests  |  
#### Claude Code Commands[​](https://docs.flagsmith.com/project-and-community/development#claude-code-commands "Direct link to Claude Code Commands")
When using Claude Code, these commands are available for e2e testing:
  * `/e2e [N]` - Run all tests (OSS + Enterprise), auto-fix failures, re-run until passing
  * `/e2e-oss [N]` - Run OSS tests only, auto-fix failures, re-run until passing
  * `/e2e-ee [N]` - Run Enterprise tests only, auto-fix failures, re-run until passing
  * `/e2e-create [description]` - Create a new test following existing patterns


The optional `[N]` argument sets `E2E_REPEAT` to run tests N additional times after passing (defaults to 0). E.g., `/e2e 5` runs tests, then repeats 5 more times to detect flakiness.
  * `/visual-regression` - Download CI baselines, run E2E with screenshot capture, compare and report


## Documentation[​](https://docs.flagsmith.com/project-and-community/development#documentation "Direct link to Documentation")
docs.flagsmith.com is built using [Docusaurus 2](https://docusaurus.io/), a modern static website generator.
### Installation[​](https://docs.flagsmith.com/project-and-community/development#installation "Direct link to Installation")

```


npm install  



```

### Local Development[​](https://docs.flagsmith.com/project-and-community/development#local-development "Direct link to Local Development")

```


make serve  



```

This command starts a local development server and opens up a browser window. Most changes are reflected live without having to restart the server.
When forwarding port 3000 from a remote server or VM, you can run the dev server on 0.0.0.0 to make it listen on the local IP.

```


npm run start -- --host 0.0.0.0  



```

### Checking your changes with prettier[​](https://docs.flagsmith.com/project-and-community/development#checking-your-changes-with-prettier "Direct link to Checking your changes with prettier")
After you make changes to the documentation, you can check the changes by running the following command:

```


make lint  



```

If you want to apply any fixes discovered, you can run the following command:

```


npx prettier <YOUR_DOC> --write  



```

### OpenAPI generator[​](https://docs.flagsmith.com/project-and-community/development#openapi-generator "Direct link to OpenAPI generator")
We are using the <https://github.com/PaloAltoNetworks/docusaurus-openapi-docs> plugin to generate the OpenAPI docs. The source schema is located in `sdk/openapi.yaml`.
To regenerate the docs, run:

```


make generate-sdk-api-docs  



```

### Build[​](https://docs.flagsmith.com/project-and-community/development#build "Direct link to Build")

```


npm run build  



```

This command generates static content into the `build` directory and can be served using any static contents hosting service.
### Deployment[​](https://docs.flagsmith.com/project-and-community/development#deployment "Direct link to Deployment")
This site is set to auto deploy to Vercel.
[Previous Contributing Guide](https://docs.flagsmith.com/project-and-community/contributing)[Next Release Notes](https://docs.flagsmith.com/project-and-community/release-notes)
  * [Flagsmith API](https://docs.flagsmith.com/project-and-community/development#flagsmith-api)
    * [Local development](https://docs.flagsmith.com/project-and-community/development#local-development)
    * [Code guidelines: testing](https://docs.flagsmith.com/project-and-community/development#code-guidelines-testing)
    * [Code guidelines: metrics](https://docs.flagsmith.com/project-and-community/development#code-guidelines-metrics)
    * [Code guidelines: logs](https://docs.flagsmith.com/project-and-community/development#code-guidelines-logs)
    * [Code guidelines: feature flags (Flagsmith on Flagsmith)](https://docs.flagsmith.com/project-and-community/development#code-guidelines-feature-flags-flagsmith-on-flagsmith)
    * [Code guidelines: migrations](https://docs.flagsmith.com/project-and-community/development#code-guidelines-migrations)
    * [Code guidelines: typing](https://docs.flagsmith.com/project-and-community/development#code-guidelines-typing)
    * [Code guidelines: design and architecture](https://docs.flagsmith.com/project-and-community/development#code-guidelines-design-and-architecture)
  * [Flagsmith Frontend](https://docs.flagsmith.com/project-and-community/development#flagsmith-frontend)
    * [Docker-based development](https://docs.flagsmith.com/project-and-community/development#docker-based-development)
    * [Local development](https://docs.flagsmith.com/project-and-community/development#local-development)
    * [Environment configuration](https://docs.flagsmith.com/project-and-community/development#environment-configuration)
    * [Code guidelines](https://docs.flagsmith.com/project-and-community/development#code-guidelines)
    * [E2E Testing](https://docs.flagsmith.com/project-and-community/development#e2e-testing)
  * [Documentation](https://docs.flagsmith.com/project-and-community/development#documentation)
    * [Installation](https://docs.flagsmith.com/project-and-community/development#installation)
    * [Local Development](https://docs.flagsmith.com/project-and-community/development#local-development)
    * [Checking your changes with prettier](https://docs.flagsmith.com/project-and-community/development#checking-your-changes-with-prettier)
    * [OpenAPI generator](https://docs.flagsmith.com/project-and-community/development#openapi-generator)
    * [Build](https://docs.flagsmith.com/project-and-community/development#build)
    * [Deployment](https://docs.flagsmith.com/project-and-community/development#deployment)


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