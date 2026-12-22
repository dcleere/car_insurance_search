import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

County = Literal[
    "Carlow",
    "Cavan",
    "Clare",
    "Cork",
    "Donegal",
    "Dublin",
    "Galway",
    "Kerry",
    "Kildare",
    "Kilkenny",
    "Laois",
    "Leitrim",
    "Limerick",
    "Longford",
    "Louth",
    "Mayo",
    "Meath",
    "Monaghan",
    "Offaly",
    "Roscommon",
    "Sligo",
    "Tipperary",
    "Waterford",
    "Westmeath",
    "Wexford",
    "Wicklow",
]
CoverageType = Literal["third_party", "third_party_fire_theft", "comprehensive"]
EstimateCoverageType = Literal["third_party", "third_party_fire_theft", "comprehensive", "not_stated"]
BillingPeriod = Literal["monthly", "annual", "not_stated"]
AgeBand = Literal["under_25", "25_39", "40_59", "60_plus"]
LicenceExperienceBand = Literal["under_2", "2_5", "6_10", "over_10"]
NoClaimsBonusBand = Literal["0", "1_2", "3_5", "6_plus"]
ClaimsHistory = Literal["none", "some", "prefer_not_to_say"]
MileageBand = Literal["under_10000", "10000_15000", "15000_20000", "over_20000"]
Usage = Literal["social_only", "commuting", "business"]
ExcessBand = Literal["no_preference", "up_to_500", "501_1000", "over_1000"]
Modifications = Literal["none", "yes", "prefer_not_to_say"]


class QuoteDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    county: County
    coverage_type: CoverageType
    driver_age_band: AgeBand
    licence_experience_band: LicenceExperienceBand
    no_claims_bonus_band: NoClaimsBonusBand
    claims_history: ClaimsHistory
    vehicle_year: int = Field(ge=1980)
    vehicle_make: str = Field(min_length=1, max_length=50)
    vehicle_model: str = Field(min_length=1, max_length=50)
    annual_mileage_band: MileageBand
    usage: Usage
    named_drivers: int = Field(ge=1, le=5, description="Total drivers including the policyholder")
    voluntary_excess_band: ExcessBand
    modifications: Modifications = "prefer_not_to_say"

    @field_validator("vehicle_year")
    @classmethod
    def validate_vehicle_year(cls, value: int) -> int:
        if value > date.today().year + 1:
            raise ValueError("Vehicle year cannot be later than next year")
        return value

    @field_validator("vehicle_make", "vehicle_model")
    @classmethod
    def validate_vehicle_text(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .+()-]{0,49}", value):
            raise ValueError("Enter only the vehicle make or model, without contact or identity details")
        return value


class PriceRange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_eur: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    max_eur: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

    @model_validator(mode="after")
    def validate_order(self) -> "PriceRange":
        if self.min_eur > self.max_eur:
            raise ValueError("Price range minimum cannot exceed its maximum")
        return self


class QuoteEstimate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    provider: str = Field(min_length=1, max_length=100)
    source_title: str = Field(min_length=1, max_length=200)
    source_url: str
    source_date: str | None = Field(default=None, max_length=120)
    price_eur: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    price_range_eur: PriceRange | None = None
    currency: Literal["EUR"]
    billing_period: BillingPeriod
    coverage_type: EstimateCoverageType
    voluntary_excess_eur: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=8,
        decimal_places=2,
    )
    evidence: str = Field(min_length=3, max_length=1000)

    @model_validator(mode="before")
    @classmethod
    def split_range_string(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("price_eur"), str):
            match = re.fullmatch(
                r"\s*(\d+(?:\.\d{1,2})?)\s*[-–]\s*(\d+(?:\.\d{1,2})?)\s*",
                data["price_eur"],
            )
            if match:
                data = dict(data)
                data["price_eur"] = None
                data["price_range_eur"] = {
                    "min_eur": match.group(1),
                    "max_eur": match.group(2),
                }
        return data

    @model_validator(mode="after")
    def validate_price(self) -> "QuoteEstimate":
        if (self.price_eur is None) == (self.price_range_eur is None):
            raise ValueError("Provide exactly one of price_eur or price_range_eur")
        return self

    @field_validator("source_url")
    @classmethod
    def validate_source_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Source URL must be a public HTTP(S) URL without embedded credentials")
        return value


def build_search_plan(details: QuoteDetails) -> dict[str, Any]:
    coverage_labels = {
        "third_party": "third party",
        "third_party_fire_theft": "third party fire and theft",
        "comprehensive": "comprehensive",
    }
    age_labels = {
        "under_25": "under 25",
        "25_39": "25 to 39",
        "40_59": "40 to 59",
        "60_plus": "60 or over",
    }
    mileage_labels = {
        "under_10000": "under 10000 km",
        "10000_15000": "10000 to 15000 km",
        "15000_20000": "15000 to 20000 km",
        "over_20000": "over 20000 km",
    }
    coverage = coverage_labels[details.coverage_type]
    vehicle = f"{details.vehicle_year} {details.vehicle_make} {details.vehicle_model}"
    queries = [
        f"site:ie car insurance {coverage} public estimate {details.county} {vehicle}",
        (
            f"site:ie car insurance average cost {coverage} "
            f"driver {age_labels[details.driver_age_band]} "
            f"{mileage_labels[details.annual_mileage_band]}"
        ),
        f"site:ie {details.vehicle_make} {details.vehicle_model} insurance group car Ireland",
    ]
    return {
        "status": "ready",
        "queries": queries,
        "search_profile": {
            "county": details.county,
            "coverage_type": details.coverage_type,
            "driver_age_band": details.driver_age_band,
            "vehicle_year": details.vehicle_year,
            "vehicle_make": details.vehicle_make,
            "vehicle_model": details.vehicle_model,
            "annual_mileage_band": details.annual_mileage_band,
            "usage": details.usage,
        },
        "excluded_from_search": [
            "claims_history",
            "no_claims_bonus_band",
            "licence_experience_band",
            "named_drivers",
            "voluntary_excess_band",
            "modifications",
        ],
        "source_priority": [
            "official Irish insurer",
            "Irish broker",
            "Irish comparison service",
        ],
    }


def build_estimate_comparison(estimates: list[QuoteEstimate]) -> dict[str, Any]:
    checked_on = datetime.now(timezone.utc).date().isoformat()
    disclaimer = "Public estimates only; these are not personalized or bindable quotes."
    if not estimates:
        return {
            "checked_on": checked_on,
            "like_for_like": False,
            "estimates": [],
            "warnings": [disclaimer, "No estimates were supplied; do not invent a price."],
        }

    normalized: list[tuple[Decimal, dict[str, Any]]] = []
    for estimate in estimates:
        factor = (
            12
            if estimate.billing_period == "monthly"
            else (1 if estimate.billing_period == "annual" else None)
        )
        row = {
            "provider": estimate.provider,
            "source_title": estimate.source_title,
            "source_url": estimate.source_url,
            "source_date": estimate.source_date,
            "currency": estimate.currency,
            "billing_period": estimate.billing_period,
            "coverage_type": estimate.coverage_type,
            "voluntary_excess_eur": (
                f"{estimate.voluntary_excess_eur:.2f}"
                if estimate.voluntary_excess_eur is not None
                else None
            ),
            "evidence": estimate.evidence,
        }
        if estimate.price_range_eur is not None:
            annual_range = None
            annualization = "not_stated"
            if factor is not None:
                annual_min = estimate.price_range_eur.min_eur * factor
                annual_max = estimate.price_range_eur.max_eur * factor
                annual_range = {
                    "min_eur": f"{annual_min:.2f}",
                    "max_eur": f"{annual_max:.2f}",
                }
                annualization = (
                    "monthly_x12_range"
                    if estimate.billing_period == "monthly"
                    else "annual_range"
                )
            row.update(
                {
                    "price_eur": None,
                    "price_range_eur": {
                        "min_eur": f"{estimate.price_range_eur.min_eur:.2f}",
                        "max_eur": f"{estimate.price_range_eur.max_eur:.2f}",
                    },
                    "annual_equivalent_eur": None,
                    "annual_equivalent_range_eur": annual_range,
                    "annualization": annualization,
                }
            )
            normalized.append((estimate.price_range_eur.min_eur, row))
            continue

        if estimate.price_eur is None:
            raise ValueError("Price validation failed")
        annual_amount = estimate.price_eur * factor if factor is not None else None
        annualization = "not_stated"
        if factor is not None:
            annualization = "monthly_x12" if estimate.billing_period == "monthly" else "annual"
        row.update(
            {
                "price_eur": f"{estimate.price_eur:.2f}",
                "price_range_eur": None,
                "annual_equivalent_eur": (
                    f"{annual_amount:.2f}" if annual_amount is not None else None
                ),
                "annual_equivalent_range_eur": None,
                "annualization": annualization,
            }
        )
        normalized.append((annual_amount if annual_amount is not None else estimate.price_eur, row))

    coverages = {estimate.coverage_type for estimate in estimates}
    excesses = {estimate.voluntary_excess_eur for estimate in estimates}
    like_for_like = (
        len(estimates) > 1
        and len(coverages) == 1
        and "not_stated" not in coverages
        and len(excesses) == 1
        and None not in excesses
        and all(estimate.price_eur is not None for estimate in estimates)
        and all(estimate.billing_period != "not_stated" for estimate in estimates)
    )
    warnings = [disclaimer]
    if len(estimates) < 2:
        warnings.append("Only one estimate was found; no comparison or ranking is available.")
    if not like_for_like and len(estimates) > 1:
        warnings.append(
            "Coverage types, excesses, price types, or billing periods differ or are missing; preserve source order and do not rank or identify a lowest price."
        )
    if any(estimate.price_range_eur is not None for estimate in estimates):
        warnings.append("Price ranges are benchmarks, not point estimates; do not rank them.")
    if any(estimate.billing_period == "not_stated" for estimate in estimates):
        warnings.append(
            "Some sources do not state the billing period; annual equivalents are unavailable for those estimates."
        )
    if any(estimate.billing_period == "monthly" for estimate in estimates):
        warnings.append(
            "Monthly prices are annualized by multiplying by 12; fees and future price changes can alter the actual annual premium."
        )
    if any(not estimate.source_date for estimate in estimates):
        warnings.append("Some sources have no publication date; verify that the price is current with the provider.")

    if like_for_like:
        normalized.sort(key=lambda item: item[0])

    return {
        "checked_on": checked_on,
        "like_for_like": like_for_like,
        "estimates": [row for _, row in normalized],
        "warnings": warnings,
    }
