from django.test import TestCase, override_settings
from django.conf import settings
from unittest.mock import patch
import os

from .models import EmailRecord
from .vector_store import add_email_to_index, search_emails, collection

# Override settings to use a test ChromaDB directory, though we'll mock the actual Ollama call
class SemanticSearchIsolationTest(TestCase):
    def setUp(self):
        # We need to ensure the collection is clean for testing
        # For a robust test without hitting Ollama, we mock the get_ollama_embedding function
        pass

    @patch('mailer.vector_store.get_ollama_embedding')
    def test_cross_user_isolation(self, mock_embedding):
        # Mock embedding to return dummy vectors
        mock_embedding.return_value = [0.1, 0.2, 0.3] * 128  # Dummy 384-d vector

        user_a = "alice@example.com"
        user_b = "bob@example.com"

        # Create dummy emails in DB
        EmailRecord.objects.create(
            user_owner=user_a,
            message_id="alice_msg_1",
            subject="Alice's confidential email",
            body="Secret stuff",
            received_at="2026-01-01T00:00:00Z"
        )
        
        EmailRecord.objects.create(
            user_owner=user_b,
            message_id="bob_msg_1",
            subject="Bob's public email",
            body="Hello world",
            received_at="2026-01-01T00:00:00Z"
        )

        # Index emails in Chroma
        add_email_to_index(user_a, "alice_msg_1", "Alice's confidential email", "Secret stuff")
        add_email_to_index(user_b, "bob_msg_1", "Bob's public email", "Hello world")

        # Perform a search as Alice
        # Even if the mock embedding is identical for all queries, the `where={"user_owner": user_a}` should filter it
        alice_results = search_emails(user_a, "dummy query")
        
        # Assert Alice only sees her own emails
        self.assertIn("alice_msg_1", alice_results)
        self.assertNotIn("bob_msg_1", alice_results)
        
        # Perform a search as Bob
        bob_results = search_emails(user_b, "dummy query")
        
        # Assert Bob only sees his own emails
        self.assertIn("bob_msg_1", bob_results)
        self.assertNotIn("alice_msg_1", bob_results)
