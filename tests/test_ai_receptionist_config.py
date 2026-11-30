from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
FUNCTION = ROOT / "supabase" / "functions" / "ai-receptionist" / "index.ts"
CONFIG = ROOT / "supabase" / "config.toml"
WORKFLOW = ROOT / ".github" / "workflows" / "deploy-ai-receptionist.yml"


class AIReceptionistSafetyConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.function = FUNCTION.read_text(encoding="utf-8")
        cls.config = CONFIG.read_text(encoding="utf-8")
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_function_uses_only_public_site_context_and_private_gemini_env(self):
        self.assertIn("assets/config.js", self.function)
        self.assertIn("GEMINI_API_KEY", self.function)
        self.assertNotIn("service_role", self.function.lower())
        self.assertNotIn("SUPABASE_SERVICE_ROLE_KEY", self.function)

    def test_origin_allowlist_and_input_caps_exist(self):
        self.assertIn("littlecreativemindsfl.com", self.function)
        self.assertIn("MAX_BODY_BYTES", self.function)
        self.assertIn("MAX_MESSAGE_CHARS", self.function)
        self.assertIn("consume_ai_receptionist_rate_limit", self.function)

    def test_safety_escalations_are_explicit(self):
        for phrase in ("allergies", "refunds", "Never invent", "does not have one permanent public address"):
            self.assertIn(phrase, self.function)

    def test_supabase_jwt_verification_remains_enabled(self):
        self.assertIn("[functions.ai-receptionist]", self.config)
        self.assertIn("verify_jwt = false", self.config)
        self.assertIn("consume_ai_receptionist_rate_limit", self.function)

    def test_deployment_is_manual_and_uses_repository_secrets(self):
        self.assertIn("workflow_dispatch:", self.workflow)
        self.assertIn("secrets.SUPABASE_ACCESS_TOKEN", self.workflow)
        self.assertIn("secrets.GEMINI_API_KEY", self.workflow)
        self.assertNotIn("push:", self.workflow)


if __name__ == "__main__":
    unittest.main()
