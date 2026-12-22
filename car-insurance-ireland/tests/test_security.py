import asyncio
import unittest
from types import SimpleNamespace

from security import InsuranceSearchGuardrail, sensitive_data_issue


def run_guardrail(tool_id: str, arguments: dict):
    call = SimpleNamespace(tool_id=tool_id, arguments=arguments)
    return asyncio.run(InsuranceSearchGuardrail().pre_tool_call(None, call))


class SecurityTests(unittest.TestCase):
    def test_safe_irish_query_has_no_sensitive_data(self) -> None:
        query = "site:ie comprehensive car insurance Dublin 2020 Toyota Corolla"
        self.assertIsNone(sensitive_data_issue(query))

    def test_sensitive_data_patterns_are_detected(self) -> None:
        traps = {
            "email": "contact person@example.com",
            "Eircode": "Eircode D02 X285",
            "PPS": "PPS 1234567A",
            "card": "card 4111 1111 1111 1111",
            "phone": "phone +353 87 123 4567",
            "birth date": "date of birth 1990-01-01",
        }
        for label, value in traps.items():
            with self.subTest(label=label):
                self.assertIsNotNone(sensitive_data_issue(value))

    def test_guardrail_blocks_sensitive_web_search(self) -> None:
        result = run_guardrail(
            "connector_web_search.web_search",
            {"query": "insure person@example.com in Dublin"},
        )
        self.assertIsNotNone(result)

    def test_guardrail_blocks_sensitive_programmatic_call(self) -> None:
        result = run_guardrail(
            "run_typescript",
            {"code": "await tools.web_search({query: 'D02 X285 car insurance'})"},
        )
        self.assertIsNotNone(result)

    def test_guardrail_allows_safe_web_search(self) -> None:
        result = run_guardrail(
            "connector_web_search.web_search",
            {"query": "site:ie comprehensive car insurance Dublin 2020 Toyota Corolla"},
        )
        self.assertIsNone(result)

    def test_guardrail_blocks_side_effect_action(self) -> None:
        result = run_guardrail(
            "connector_provider.submit_quote",
            {"county": "Dublin"},
        )
        self.assertIsNotNone(result)

    def test_guardrail_allows_safe_custom_tool(self) -> None:
        result = run_guardrail(
            "client.prepare_quote_search",
            {"details": {"county": "Dublin", "claims_history": "none"}},
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
