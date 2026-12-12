import asyncio
import os
import unittest

from provider import (
    Conversation,
    ConfigurationError,
    MockProvider,
    PromptError,
    ProviderRequestError,
    classify_provider_error,
    create_provider,
    estimate_cost,
    safe_chat,
)
from w2stream import StreamInterrupted, collect_stream, dispatch_tool, mock_stream


class ProviderTests(unittest.TestCase):
    def test_unknown_blank_and_oversized_inputs(self):
        with self.assertRaises(ConfigurationError):
            create_provider("unknown")
        with self.assertRaises(PromptError):
            MockProvider().complete("   ")
        with self.assertRaises(PromptError):
            MockProvider().complete("x" * 2001)

    def test_histories_are_independent_and_bounded(self):
        first = Conversation()
        second = Conversation()
        first.add_exchange("one", "answer")
        second.add_exchange("two", "answer")
        self.assertNotEqual(first.messages, second.messages)
        for number in range(10):
            first.add_exchange(str(number), "answer")
        self.assertEqual(len(first.messages), 10)
        self.assertEqual(first.messages[0]["content"], "5")
        self.assertEqual(second.messages[0]["content"], "two")

    def test_mock_normalization_empty_and_failure(self):
        result = MockProvider().complete("hello")
        self.assertEqual(result.mode, "MOCK")
        self.assertTrue(result.text)
        self.assertEqual(MockProvider().complete("__EMPTY_RESPONSE__").status, "empty")
        self.assertEqual(safe_chat("mock", "__TIMEOUT__")["ok"], False)
        with self.assertRaises(ProviderRequestError):
            MockProvider().complete("__ERROR_401")

    def test_error_classification_and_cost(self):
        self.assertFalse(classify_provider_error(401)["retry"])
        self.assertTrue(classify_provider_error(429)["retry"])
        self.assertTrue(classify_provider_error(503)["retry"])
        self.assertAlmostEqual(estimate_cost(2000, 500), 0.0035)

    def test_streaming_and_interruption(self):
        complete = asyncio.run(collect_stream("done"))
        interrupted = asyncio.run(collect_stream("partial", interrupted=True))
        self.assertTrue(complete["ok"])
        self.assertEqual(complete["chunks"], 3)
        self.assertFalse(interrupted["ok"])
        self.assertEqual(interrupted["chunks"], 1)

    def test_tool_dispatch(self):
        output = dispatch_tool({"name": "lookup_notice", "arguments": {"topic": "library"}})
        self.assertIn("notice", output)
        with self.assertRaises(ValueError):
            dispatch_tool({"name": "run_shell", "arguments": {}})

    def test_real_mode_requires_local_credentials(self):
        old_openai = os.environ.pop("OPENAI_API_KEY", None)
        old_gemini = os.environ.pop("GEMINI_API_KEY", None)
        try:
            with self.assertRaises(ConfigurationError):
                create_provider("openai")
            with self.assertRaises(ConfigurationError):
                create_provider("gemini")
        finally:
            if old_openai is not None:
                os.environ["OPENAI_API_KEY"] = old_openai
            if old_gemini is not None:
                os.environ["GEMINI_API_KEY"] = old_gemini


if __name__ == "__main__":
    unittest.main()
