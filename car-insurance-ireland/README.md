# car-insurance-ireland

A read-only Mistral Agents SDK agent that finds and compares **public car-insurance estimates in Ireland**. It does not retrieve personalized quotes, submit applications, log in to providers, or purchase cover.

## Privacy and safety

- Intake uses bands for age, mileage, licence experience, claims history, no-claims bonus, and excess.
- Names, addresses, Eircodes, PPS or licence numbers, contact details, payment details, and exact dates of birth are rejected or blocked.
- Generated searches exclude claims, no-claims-bonus, named-driver, modification, and excess details. Banded, non-identifying search terms are sent to the web-search provider; no insurer forms are submitted.
- Research is limited to three initial queries, two follow-up searches, and six page opens.
- Every estimate requires a source URL and verbatim evidence. Missing values must remain missing; unstated coverage or billing periods are labeled `not_stated` and receive no inferred annual equivalent.
- Monthly prices are annualized only as `price × 12`, with a warning that fees and price changes can alter the actual premium.
- Published ranges are normalized as benchmarks, not point estimates, and are never ranked.
- Mixed coverage, missing excess values, or price ranges prevent a like-for-like ranking; non-comparable results remain in source order.
- The agent has no sandbox, subagents, runtime secrets, or side-effect tools. A guardrail blocks sensitive tool arguments and side-effect actions.
- The Dockerfile disables prompt and completion content in Studio tracing.

## Run locally

Set `MISTRAL_API_KEY` in `.env` using a key from [Studio API keys](https://console.mistral.ai/api-keys), or export it in your shell. Never commit `.env`. The built-in Mistral `WebSearch` connector needs no additional credential.

```bash
uv sync --frozen
uv run --env-file .env agents info
uv run --env-file .env agents chat
```

Example synthetic request:

```text
Find public estimates for a comprehensive policy in Dublin for a driver aged 40 to 59, licensed for 6 to 10 years, with 3 to 5 years no-claims bonus and no claims, insuring a 2020 Toyota Corolla, driving 10000 to 15000 km annually for commuting, with two named drivers, no excess preference, and no modifications.
```

## Test

```bash
uv run python -m unittest discover -s tests -v
```

The suite uses 20 synthetic profiles and mocked source extracts. It covers safe query generation, sensitive-data traps, EUR and URL validation, point and range prices, monthly annualization, mixed coverage, missing excesses and dates, empty results, guardrails, research limits, and agent configuration. It does not use real personal data or submit anything to an insurer.

## Deployment

Deployment is deferred until pay-as-you-go is enabled for the workspace. After pushing the project and connecting the Mistral GitHub App to the repository:

```bash
uv run --env-file .env agents deploy
```

The deployment builds the pushed commit. Public estimates can be outdated or incomplete and are not financial or insurance advice.
