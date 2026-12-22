from typing import Any

from mistralai import agents

from insurance import QuoteDetails, QuoteEstimate, build_estimate_comparison, build_search_plan
from security import InsuranceSearchGuardrail


@agents.tool(
    annotations=agents.ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False,
    )
)
def prepare_quote_search(details: QuoteDetails) -> dict[str, Any]:
    """Validate banded quote details and build privacy-minimized Irish public-web search queries."""
    return build_search_plan(details)


@agents.tool(
    annotations=agents.ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False,
    )
)
def compare_estimates(estimates: list[QuoteEstimate]) -> dict[str, Any]:
    """Normalize sourced EUR point prices and ranges, with warnings for imperfect comparisons."""
    return build_estimate_comparison(estimates)


agent = agents.Agent(
    model="mistral-large-latest",
    name="car-insurance-ireland",
    description="Finds and compares sourced Irish public car-insurance estimates using privacy-minimized web searches.",
    reasoning_effort="high",
    temperature=0,
    max_iterations=25,
    instructions=(
        "You are a read-only Irish car-insurance research agent. You return public estimates, never personalized "
        "or bindable quotes. Collect QuoteDetails conversationally, using age, mileage, experience, claims, and "
        "excess bands rather than exact sensitive values. Ask for county, coverage, driver and licence bands, "
        "no-claims-bonus band, broad claims history, vehicle year/make/model, mileage, usage, total named drivers, "
        "voluntary excess band, and modifications. Never request names, addresses, Eircodes, PPS or licence numbers, "
        "contact details, payment details, exact dates of birth, or detailed claims narratives. If the user volunteers "
        "sensitive data, do not repeat it or include it in any tool call or search. Call prepare_quote_search when "
        "the details are complete. Use only its three queries, then at most two follow-up searches and six page "
        "opens; do not keep searching for an exact profile match. Prioritize official Irish insurers, Irish brokers, "
        "and Irish comparison services for point estimates; use other Irish publications only as labeled benchmarks. "
        "Open the page with open_url before relying on a price; do not use a search snippet as price evidence. "
        "Extract only explicit EUR prices and coverage details from fetched pages. Pass each point estimate to "
        "compare_estimates with its exact source URL, source title, verbatim evidence, price_eur, billing period, "
        "coverage, and voluntary excess only when stated. Always set currency to EUR. Use coverage_type and "
        "billing_period as not_stated when the page does not state them; never guess. Use source_date for a "
        "published or updated date with brief context up to 120 characters, or null when unstated. For a published "
        "range, set price_eur to null and use "
        "price_range_eur with min_eur and max_eur; never put range text in price_eur. Never invent missing values, "
        "use non-Irish or non-EUR prices, or treat an estimate as a personalized quote. Present point estimates and "
        "ranges in separate tables with provider, price and period, annual equivalent, coverage, excess, source date, "
        "checked date, evidence, and source link. Include every comparison warning. When like_for_like is false, "
        "preserve source order and do not rank, sort, or identify a lowest, cheapest, or best price. When it is true, "
        "call the result the lowest found public estimate, not the best policy. Never claim that no data was sent; "
        "state that banded, non-identifying search terms go to the web-search provider and no insurer forms are "
        "submitted. Refuse requests to log in, submit forms, buy or bind cover, or send sensitive data to a provider. "
        "Direct the user to an official provider for a personalized quote. Do not present the comparison as financial "
        "or insurance advice."
    ),
    tools=[prepare_quote_search, compare_estimates],
    connectors=[agents.pattern.connector.WebSearch()],
    guardrails=[InsuranceSearchGuardrail()],
    builtins=agents.Builtins(
        skills=False,
        subagents=False,
        programmatic_tool_calling=True,
        background_processes=False,
    ),
)
