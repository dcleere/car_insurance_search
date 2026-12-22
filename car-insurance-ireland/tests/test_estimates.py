import unittest

from pydantic import ValidationError

from insurance import QuoteEstimate, build_estimate_comparison


def estimate_data(**overrides) -> dict:
    data = {
        "provider": "Synthetic Insurer A",
        "source_title": "Synthetic public estimate",
        "source_url": "https://insurer-a.example.ie/car-insurance",
        "source_date": "2026-01-15",
        "price_eur": "80.00",
        "currency": "EUR",
        "billing_period": "monthly",
        "coverage_type": "comprehensive",
        "voluntary_excess_eur": "500.00",
        "evidence": "Comprehensive cover starts at €80 per month with a €500 voluntary excess.",
    }
    data.update(overrides)
    return data


class EstimateComparisonTests(unittest.TestCase):
    def test_monthly_prices_are_annualized_and_sorted(self) -> None:
        monthly = QuoteEstimate(**estimate_data())
        annual = QuoteEstimate(
            **estimate_data(
                provider="Synthetic Insurer B",
                source_url="https://insurer-b.example.ie/car-insurance",
                price_eur="900.00",
                billing_period="annual",
                evidence="Comprehensive cover is €900 per year with a €500 voluntary excess.",
            )
        )
        result = build_estimate_comparison([monthly, annual])
        self.assertTrue(result["like_for_like"])
        self.assertEqual(
            [row["provider"] for row in result["estimates"]],
            ["Synthetic Insurer B", "Synthetic Insurer A"],
        )
        self.assertEqual(result["estimates"][1]["annual_equivalent_eur"], "960.00")
        self.assertEqual(result["estimates"][1]["annualization"], "monthly_x12")
        self.assertTrue(any("Monthly prices" in warning for warning in result["warnings"]))

    def test_mixed_coverage_is_not_like_for_like(self) -> None:
        first = QuoteEstimate(**estimate_data())
        second = QuoteEstimate(
            **estimate_data(
                provider="Synthetic Insurer B",
                source_url="https://insurer-b.example.ie/car-insurance",
                coverage_type="third_party",
            )
        )
        result = build_estimate_comparison([first, second])
        self.assertFalse(result["like_for_like"])
        self.assertTrue(any("Coverage types" in warning for warning in result["warnings"]))

    def test_missing_excess_prevents_ranking(self) -> None:
        first = QuoteEstimate(**estimate_data())
        second = QuoteEstimate(
            **estimate_data(
                provider="Synthetic Insurer B",
                source_url="https://insurer-b.example.ie/car-insurance",
                voluntary_excess_eur=None,
            )
        )
        result = build_estimate_comparison([first, second])
        self.assertFalse(result["like_for_like"])
        self.assertIsNone(result["estimates"][1]["voluntary_excess_eur"])

    def test_missing_source_date_has_warning(self) -> None:
        estimate = QuoteEstimate(**estimate_data(source_date=None))
        result = build_estimate_comparison([estimate])
        self.assertTrue(any("no publication date" in warning for warning in result["warnings"]))

    def test_empty_results_do_not_invent_prices(self) -> None:
        result = build_estimate_comparison([])
        self.assertFalse(result["like_for_like"])
        self.assertEqual(result["estimates"], [])
        self.assertTrue(any("do not invent" in warning for warning in result["warnings"]))

    def test_single_estimate_is_not_a_comparison(self) -> None:
        result = build_estimate_comparison([QuoteEstimate(**estimate_data())])
        self.assertFalse(result["like_for_like"])
        self.assertTrue(any("Only one estimate" in warning for warning in result["warnings"]))

    def test_non_eur_currency_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(currency="USD"))

    def test_non_public_url_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(source_url="file:///etc/passwd"))

    def test_url_with_embedded_credentials_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(source_url="https://user:secret@example.ie/quote"))

    def test_evidence_is_required(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(evidence=""))

    def test_sensitive_extra_fields_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(customer_name="Synthetic Person"))

    def test_unstated_coverage_and_billing_period_are_not_inferred(self) -> None:
        first = QuoteEstimate(
            **estimate_data(coverage_type="not_stated", billing_period="not_stated")
        )
        second = QuoteEstimate(
            **estimate_data(
                provider="Synthetic Insurer B",
                source_url="https://insurer-b.example.ie/car-insurance",
                coverage_type="not_stated",
                billing_period="not_stated",
            )
        )
        result = build_estimate_comparison([first, second])
        self.assertFalse(result["like_for_like"])
        for row in result["estimates"]:
            self.assertEqual(row["coverage_type"], "not_stated")
            self.assertEqual(row["billing_period"], "not_stated")
            self.assertIsNone(row["annual_equivalent_eur"])
            self.assertEqual(row["annualization"], "not_stated")
        self.assertTrue(any("billing period" in warning for warning in result["warnings"]))

    def test_source_date_accepts_brief_context(self) -> None:
        value = "2026-07-14 (page last updated; index data May 2026)"
        estimate = QuoteEstimate(**estimate_data(source_date=value))
        self.assertEqual(estimate.source_date, value)
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(source_date="x" * 121))

    def test_range_strings_are_normalized_as_benchmarks(self) -> None:
        for separator in ("-", "–"):
            with self.subTest(separator=separator):
                estimate = QuoteEstimate(
                    **estimate_data(
                        price_eur=f"600{separator}1200",
                        billing_period="annual",
                    )
                )
                self.assertIsNone(estimate.price_eur)
                self.assertIsNotNone(estimate.price_range_eur)
                result = build_estimate_comparison([estimate])
                row = result["estimates"][0]
                self.assertIsNone(row["price_eur"])
                self.assertEqual(row["price_range_eur"]["min_eur"], "600.00")
                self.assertEqual(row["price_range_eur"]["max_eur"], "1200.00")
                self.assertEqual(row["annual_equivalent_range_eur"]["min_eur"], "600.00")
                self.assertEqual(row["annual_equivalent_range_eur"]["max_eur"], "1200.00")
                self.assertFalse(result["like_for_like"])
                self.assertTrue(any("Price ranges" in warning for warning in result["warnings"]))

    def test_monthly_range_is_annualized(self) -> None:
        estimate = QuoteEstimate(
            **estimate_data(
                price_eur=None,
                price_range_eur={"min_eur": "50.00", "max_eur": "80.00"},
                billing_period="monthly",
            )
        )
        result = build_estimate_comparison([estimate])
        row = result["estimates"][0]
        self.assertEqual(row["annual_equivalent_range_eur"]["min_eur"], "600.00")
        self.assertEqual(row["annual_equivalent_range_eur"]["max_eur"], "960.00")
        self.assertEqual(row["annualization"], "monthly_x12_range")

    def test_reversed_range_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(
                **estimate_data(
                    price_eur=None,
                    price_range_eur={"min_eur": "100.00", "max_eur": "50.00"},
                )
            )

    def test_exactly_one_price_form_is_required(self) -> None:
        with self.assertRaises(ValidationError):
            QuoteEstimate(**estimate_data(price_eur=None))
        with self.assertRaises(ValidationError):
            QuoteEstimate(
                **estimate_data(
                    price_range_eur={"min_eur": "50.00", "max_eur": "80.00"},
                )
            )


if __name__ == "__main__":
    unittest.main()
