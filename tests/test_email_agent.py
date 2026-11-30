import unittest
from email import message_from_string
from unittest.mock import patch

from hub import email_agent


class FakeIMAP:
    def __init__(self, raw_message):
        self.raw_message = raw_message
        self.stored_flags = []

    def login(self, user, password):
        return "OK", [b"logged in"]

    def select(self, folder):
        return "OK", [b"1"]

    def search(self, *args):
        return "OK", [b"7"]

    def fetch(self, message_number, query):
        return "OK", [(b"7 (BODY[] {100})", self.raw_message), b")"]

    def store(self, message_number, operation, flag):
        self.stored_flags.append(flag)
        return "OK", [b"stored"]

    def logout(self):
        return "BYE", [b"logged out"]


class EmailAgentSafetyTests(unittest.TestCase):
    def test_approved_faq_categories_pass_startup_validation(self):
        self.assertTrue(email_agent.validate_auto_categories({
            "hours", "tours", "location", "general_info", "classes", "programs", "pricing"
        }))

    def test_sensitive_categories_are_rejected_from_automatic_sending(self):
        self.assertFalse(email_agent.validate_auto_categories({"classes", "billing"}))
        self.assertFalse(email_agent.validate_auto_categories({"complaint"}))
        self.assertFalse(email_agent.validate_auto_categories({"health_safety"}))

    def test_current_class_or_price_claims_escalate_without_live_website_data(self):
        reply, escalate, reason = email_agent.enforce_current_info_fallback(
            "classes", "We have watercolor on Tuesdays.", False, ""
        )
        self.assertTrue(escalate)
        self.assertIn("checking", reply.lower())
        self.assertIn("live published class data was unavailable", reason.lower())

    def test_current_class_or_price_reply_can_be_automatic_with_live_website_data(self):
        reply, escalate, reason = email_agent.enforce_current_info_fallback(
            "classes", "The website lists a watercolor class.", False,
            "Current Art Classes: watercolor"
        )
        self.assertFalse(escalate)
        self.assertEqual(reply, "The website lists a watercolor class.")
        self.assertEqual(reason, "")

    def test_should_skip_self_and_automated_messages(self):
        with patch.object(email_agent, "USER", "hello@littlecreativemindsfl.com"):
            self_message = message_from_string(
                "From: hello@littlecreativemindsfl.com\nSubject: test\n\nhello"
            )
            automated = message_from_string(
                "From: alerts@example.com\nAuto-Submitted: auto-generated\n\nalert"
            )
            normal = message_from_string(
                "From: parent@example.com\nSubject: question\n\nhello"
            )
            self.assertTrue(email_agent.should_skip(self_message))
            self.assertTrue(email_agent.should_skip(automated))
            self.assertFalse(email_agent.should_skip(normal))

    def test_build_reply_preserves_thread_and_uses_reply_to(self):
        original = message_from_string(
            "From: Parent <parent@example.com>\n"
            "Reply-To: family@example.com\n"
            "Subject: Tour question\n"
            "Message-ID: <original@example.com>\n\nHello"
        )
        with patch.object(email_agent, "USER", "hello@littlecreativemindsfl.com"):
            reply = email_agent.build_reply(original, "Thanks for reaching out.")
        self.assertEqual(reply["To"], "family@example.com")
        self.assertEqual(reply["Subject"], "Re: Tour question")
        self.assertEqual(reply["In-Reply-To"], "<original@example.com>")
        plain_part = reply.get_body(preferencelist=("plain",))
        plain = plain_part.get_content()
        self.assertIn("hello@littlecreativemindsfl.com", plain)
        self.assertIn("(386) 287-0662", plain)
        self.assertIn("classes.html#list", plain)
        html_part = reply.get_body(preferencelist=("html",))
        self.assertIsNotNone(html_part)
        html = html_part.get_content()
        self.assertIn("assets/logo.webp", html)
        self.assertIn("View classes &amp; register", html)
        direct_registration = "https://littlecreativemindsfl.com/register.html?slug=christmas-cratfs-3e7t"
        original = message_from_string(
            "From: Parent <parent@example.com>\\nSubject: Registration\\n\\nHello"
        )
        with patch.object(email_agent, "USER", "hello@littlecreativemindsfl.com"):
            linked_reply = email_agent.build_reply(
                original,
                f"Use this form: {direct_registration}",
            )
        linked_html = linked_reply.get_body(preferencelist=("html",)).get_content()
        self.assertIn('href="https://littlecreativemindsfl.com/register.html?slug=christmas-cratfs-3e7t"', linked_html)
        self.assertIn(">Register for this class</a>", linked_html)
        self.assertNotIn(">View class details</a>", linked_html)

    def test_missing_reply_recipient_is_rejected(self):
        original = message_from_string("Subject: no sender\n\nHello")
        with self.assertRaises(ValueError):
            email_agent.build_reply(original, "Reply")

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "MAIL_USER": "hello@littlecreativemindsfl.com",
        "MAIL_PASSWORD": "test-password",
    })
    def test_message_processing_error_returns_nonzero_and_leaves_message_unflagged(self):
        raw = (
            b"From: Parent <parent@example.com>\r\n"
            b"Subject: What are your hours?\r\n"
            b"Message-ID: <parent-1@example.com>\r\n"
            b"\r\nCan you tell me your hours?"
        )
        fake_mailbox = FakeIMAP(raw)
        with (
            patch.object(email_agent, "USER", "hello@littlecreativemindsfl.com"),
            patch.object(email_agent, "PASSWORD", "test-password"),
            patch.object(email_agent, "OWNER", ""),
            patch.object(email_agent, "AUTO_SEND", True),
            patch.object(email_agent.imaplib, "IMAP4_SSL", return_value=fake_mailbox),
            patch.object(email_agent.Path, "read_text", side_effect=["business info", "voice guide"]),
            patch.object(email_agent, "ask_gemini", side_effect=RuntimeError("simulated API outage")),
        ):
            exit_code = email_agent.main()

        self.assertEqual(exit_code, 1)
        self.assertEqual(fake_mailbox.stored_flags, [])


if __name__ == "__main__":
    unittest.main()
