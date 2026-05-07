import imaplib
import email
from django.shortcuts import render, redirect
from datetime import datetime
from email.utils import parsedate_to_datetime
from .models import EmailRecord
# Import your AI function if it's in a different file
from .utils import ask_ai_category, get_body_helper

def login_view(request):
    if request.method == "POST":
        email_addr = request.POST.get('email')
        app_password = request.POST.get('password')

        try:
            # Step 1: Validation Handshake
            # We try to login to Gmail once to see if the credentials are valid
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(email_addr, app_password)
            mail.logout()

            # Step 2: Session Storage
            # If successful, save to session so other views can use them
            request.session['email'] = email_addr
            request.session['password'] = app_password
            return redirect('dashboard') # Send to your display_emails view

        except imaplib.IMAP4.error:
            return render(request, 'mailer/login.html', {
                'error': 'Invalid Gmail or App Password. Ensure IMAP is enabled!'
            })
    return render(request, 'mailer/login.html')


def sync_emails(request):
    user_email = request.session.get('email')
    password = request.session.get("password")

    if not user_email or not password:
        return redirect('login')

    try:
        # Connect to Gmail
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(user_email, password)
        mail.select("inbox")

        # Get the IDs
        _, search_data = mail.search(None, 'ALL')
        mail_ids = search_data[0].split() # We turn the string of IDs into a list

        # Loop through the last 10 emails (indented correctly now)
        for i in mail_ids[-10:]:
            status, data = mail.fetch(i, '(RFC822)')
            if status != 'OK':
                continue
            msg = email.message_from_bytes(data[0][1])
            # Extract content using the logic we learned
            email_body = get_body_helper(msg) # You need to define this function below!
            ai_label = ask_ai_category(msg['Subject'], email_body) # And this one!

            # Save to Database
            EmailRecord.objects.get_or_create(
                message_id=f"{user_email}_{i.decode()}",
                defaults={
                    'user_owner': user_email,
                    'subject': msg.get('Subject', 'No Subject'),
                    'sender': msg.get('From', 'Unknown'),
                    'body': email_body,
                    'category': ai_label,
                    'received_at': parsedate_to_datetime(msg.get('Date'))
                }
            )
        mail.logout()
        return redirect('display_emails') # Send them to the dashboard after sync

    except Exception as e:
        print(f"Error: {e}") # This helps you debug in the terminal
        return render(request, 'login.html', {'error': 'Sync failed. Check connection/credentials.'})
def display_emails(request):
    # 1. Start with only the emails belonging to the logged-in user
    user_email = request.session.get('email')
    if not user_email:
        return redirect('login')

    # Fetch emails for this user, newest first
    emails = EmailRecord.objects.filter(user_owner=user_email).order_by('-received_at')

    # 2. Get the filter from the URL (?filter_type=...)
    f_type = request.GET.get('filter_type')

    # 3. Apply Filtering Logic
    if f_type == 'unseen':
        # Filter based on the 'is_read' field in your Model
        emails = emails.filter(is_read=False)
    elif f_type == 'today':
        # Filter by the current date
        emails = emails.filter(received_at__date=datetime.today())
    elif f_type == 'spam':
    # This 'icontains' helps find 'Spam' even if it's 'AI-Spam' or 'spam'emails = emails.filter(category__icontains='Spam')
        emails = emails.filter(category__icontains='Spam')
    elif f_type == 'placement':
        # Perfect for your B.Tech placement tracking!
        emails = emails.filter(category__icontains='Placement')

    # 4. Return the data to the Dashboard Template
    return render(request, 'mailer/dashboard.html', {
        'emails': emails,
        'current_filter': f_type or 'All Mail'
    })