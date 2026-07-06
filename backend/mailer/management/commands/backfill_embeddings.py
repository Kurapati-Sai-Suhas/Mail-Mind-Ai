from django.core.management.base import BaseCommand
from mailer.models import EmailRecord
from mailer.vector_store import add_email_to_index
import time

class Command(BaseCommand):
    help = 'Backfills vector embeddings into ChromaDB for all existing EmailRecords.'

    def handle(self, *args, **kwargs):
        # We process all records
        records = EmailRecord.objects.all()
        total = records.count()
        self.stdout.write(self.style.SUCCESS(f'Found {total} emails to backfill.'))
        
        success = 0
        failed = 0
        
        for i, record in enumerate(records, 1):
            self.stdout.write(f"Processing {i}/{total}: {record.message_id}...")
            
            try:
                # We use the raw body for embedding, up to 1000 chars as per the service layer
                res = add_email_to_index(
                    user_email=record.user_owner,
                    message_id=record.message_id,
                    subject=record.subject,
                    body_preview=record.body
                )
                
                if res:
                    success += 1
                else:
                    failed += 1
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Failed to embed {record.message_id}: {e}"))
                failed += 1
                
            # Optional: Sleep slightly to prevent hammering the local Ollama instance too hard
            time.sleep(0.1)
            
        self.stdout.write(self.style.SUCCESS(f'Backfill complete! Success: {success}, Failed: {failed}'))
