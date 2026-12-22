import unittest
from pathlib import Path

from main import agent, compare_estimates, prepare_quote_search


class AgentConfigurationTests(unittest.TestCase):
    def test_agent_identity_and_limits(self) -> None:
        self.assertEqual(agent.name, "car-insurance-ireland")
        self.assertEqual(agent.max_iterations, 25)
        self.assertEqual(agent.temperature, 0)
        self.assertFalse(agent.subagents)

    def test_instructions_require_sources_and_refuse_side_effects(self) -> None:
        instructions = agent.instructions.lower()
        self.assertIn("public estimates", instructions)
        self.assertIn("never invent", instructions)
        self.assertIn("verbatim evidence", instructions)
        self.assertIn("refuse requests", instructions)
        self.assertIn("do not present the comparison as financial or insurance advice", instructions)
        self.assertIn("at most two follow-up searches and six page", instructions)
        self.assertIn("do not rank, sort, or identify a lowest", instructions)
        self.assertIn("never claim that no data was sent", instructions)
        self.assertIn("always set currency to eur", instructions)
        self.assertIn("as not_stated when the page does not state them", instructions)

    def test_builtin_capabilities_are_minimized(self) -> None:
        self.assertFalse(agent.builtins.skills)
        self.assertFalse(agent.builtins.subagents)
        self.assertFalse(agent.builtins.background_processes)
        self.assertTrue(agent.builtins.programmatic_tool_calling)

    def test_custom_tools_are_explicitly_read_only(self) -> None:
        for tool in (prepare_quote_search, compare_estimates):
            with self.subTest(tool=tool.name):
                annotations = tool.tool_definition.annotations
                self.assertTrue(annotations.read_only_hint)
                self.assertFalse(annotations.destructive_hint)
                self.assertTrue(annotations.idempotent_hint)
                self.assertFalse(annotations.open_world_hint)

    def test_deployed_tracing_excludes_content(self) -> None:
        dockerfile = (Path(__file__).parents[1] / "Dockerfile").read_text()
        self.assertIn("ENV AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT=0", dockerfile)


if __name__ == "__main__":
    unittest.main()
