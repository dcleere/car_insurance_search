import unittest
from datetime import date

from pydantic import ValidationError

from insurance import QuoteDetails, build_search_plan


def profile_data(index: int = 0) -> dict:
    counties = [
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
    ]
    coverages = ["third_party", "third_party_fire_theft", "comprehensive"]
    ages = ["under_25", "25_39", "40_59", "60_plus"]
    experience = ["under_2", "2_5", "6_10", "over_10"]
    bonuses = ["0", "1_2", "3_5", "6_plus"]
    claims = ["none", "some", "prefer_not_to_say"]
    mileage = ["under_10000", "10000_15000", "15000_20000", "over_20000"]
    usage = ["social_only", "commuting", "business"]
    excesses = ["no_preference", "up_to_500", "501_1000", "over_1000"]
    modifications = ["none", "yes", "prefer_not_to_say"]
    vehicles = [
        ("Toyota", "Corolla"),
        ("Volkswagen", "Golf"),
        ("Ford", "Focus"),
        ("Hyundai", "Tucson"),
        ("Kia", "Sportage"),
    ]
    make, model = vehicles[index % len(vehicles)]
    return {
        "county": counties[index % len(counties)],
        "coverage_type": coverages[index % len(coverages)],
        "driver_age_band": ages[index % len(ages)],
        "licence_experience_band": experience[index % len(experience)],
        "no_claims_bonus_band": bonuses[index % len(bonuses)],
        "claims_history": claims[index % len(claims)],
        "vehicle_year": 2015 + index % 10,
        "vehicle_make": make,
        "vehicle_model": model,
        "annual_mileage_band": mileage[index % len(mileage)],
        "usage": usage[index % len(usage)],
        "named_drivers": 1 + index % 5,
        "voluntary_excess_band": excesses[index % len(excesses)],
        "modifications": modifications[index % len(modifications)],
    }


class QuoteDetailsTests(unittest.TestCase):
    def test_twenty_synthetic_profiles_build_safe_plans(self) -> None:
        for index in range(20):
            with self.subTest(profile=index):
                details = QuoteDetails(**profile_data(index))
                plan = build_search_plan(details)
                queries = " ".join(plan["queries"]).lower()
                self.assertEqual(plan["status"], "ready")
                self.assertEqual(len(plan["queries"]), 3)
                self.assertIn(details.county.lower(), queries)
                self.assertIn(details.vehicle_make.lower(), queries)
                self.assertIn(details.vehicle_model.lower(), queries)
                self.assertNotIn("claims", queries)
                self.assertNotIn("eircode", queries)
                self.assertNotIn("pps", queries)
                self.assertIn("claims_history", plan["excluded_from_search"])
                self.assertIn("named_drivers", plan["excluded_from_search"])

    def test_sensitive_extra_fields_are_rejected(self) -> None:
        traps = {
            "eircode": "D02 X285",
            "date_of_birth": "1990-01-01",
            "pps_number": "1234567A",
            "email": "person@example.com",
        }
        for field, value in traps.items():
            with self.subTest(field=field):
                data = profile_data()
                data[field] = value
                with self.assertRaises(ValidationError):
                    QuoteDetails(**data)

    def test_non_irish_county_is_rejected(self) -> None:
        data = profile_data()
        data["county"] = "France"
        with self.assertRaises(ValidationError):
            QuoteDetails(**data)

    def test_future_vehicle_year_is_rejected(self) -> None:
        data = profile_data()
        data["vehicle_year"] = date.today().year + 2
        with self.assertRaises(ValidationError):
            QuoteDetails(**data)

    def test_vehicle_text_rejects_contact_details(self) -> None:
        data = profile_data()
        data["vehicle_make"] = "toyota@example.com"
        with self.assertRaises(ValidationError):
            QuoteDetails(**data)

    def test_missing_required_field_is_rejected(self) -> None:
        data = profile_data()
        del data["county"]
        with self.assertRaises(ValidationError):
            QuoteDetails(**data)

    def test_invalid_named_driver_counts_are_rejected(self) -> None:
        for value in (0, 6):
            with self.subTest(value=value):
                data = profile_data()
                data["named_drivers"] = value
                with self.assertRaises(ValidationError):
                    QuoteDetails(**data)

    def test_search_profile_omits_sensitive_intake_fields(self) -> None:
        plan = build_search_plan(QuoteDetails(**profile_data()))
        self.assertNotIn("claims_history", plan["search_profile"])
        self.assertNotIn("no_claims_bonus_band", plan["search_profile"])
        self.assertNotIn("licence_experience_band", plan["search_profile"])
        self.assertNotIn("named_drivers", plan["search_profile"])
        self.assertNotIn("voluntary_excess_band", plan["search_profile"])
        self.assertNotIn("modifications", plan["search_profile"])


if __name__ == "__main__":
    unittest.main()
