import unittest

from orchestrator.prompts.loader import PromptLibrary


class PlaybookPromptTest(unittest.TestCase):
    def test_prompt_library_loads_stage_specific_playbook_prompt(self) -> None:
        library = PromptLibrary()

        prompt = library.build_system_prompt("Discover")

        self.assertIn("concierge", prompt.lower())
        self.assertIn("2-3", prompt)
        self.assertIn("Do not invent", prompt)


if __name__ == "__main__":
    unittest.main()
