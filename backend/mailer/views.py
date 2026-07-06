from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from datetime import datetime
from .models import EmailRecord, SyncHistory
from .services import sync_emails_for_user
from .vector_store import search_emails

def dashboard_redirect(request):
    if request.session.get('email'):
        return redirect('dashboard')
    return redirect('login')

def login_view(request):
    if request.method == "POST":
        email_addr = request.POST.get('email', '').strip()
        # Remove spaces in case they copy-pasted the 16-char password with spaces
        app_password = request.POST.get('password', '').replace(' ', '').strip()
        
        import imaplib
        try:
            mail = imaplib.IMAP4_SSL('imap.gmail.com')
            mail.login(email_addr, app_password)
            mail.logout()
            
            request.session['email'] = email_addr
            request.session['app_password'] = app_password
            return redirect('dashboard')
        except Exception as e:
            print(f"Login failed for {email_addr}. Reason: {e}")
            return render(request, 'mailer/login.html', {"error": f"Login failed: {e}"})
            
    return render(request, 'mailer/login.html')

def sync_emails(request):
    user_email = request.session.get('email')
    app_password = request.session.get('app_password')
    
    if not user_email or not app_password:
        return redirect('login')
        
    sync_emails_for_user(user_email, app_password)
    return redirect('dashboard')

def display_emails(request, category=None):
    user_email = request.session.get('email')
    if not user_email:
        return redirect('login')

    emails = EmailRecord.objects.filter(user_owner=user_email).order_by('-received_at')
    
    counts = {
        'total': emails.count(),
        'spam': emails.filter(category='Spam').count(),
        'placement': emails.filter(category='Placement').count(),
        'bill': emails.filter(category='Bill').count(),
        'personal': emails.filter(category='Personal').count(),
        'unclassified': emails.filter(category='Unclassified').count(),
    }
    
    if category:
        emails = emails.filter(category__iexact=category)
        
    latest_sync = SyncHistory.objects.filter(user_owner=user_email).order_by('-synced_at').first()

    return render(request, "mailer/Dashboard.html", {
        "emails": emails, 
        "counts": counts,
        "latest_sync": latest_sync
    })

def relabel_email(request, email_id):
    if request.method == "POST":
        user_email = request.session.get('email')
        if not user_email:
            return JsonResponse({'error': 'Unauthorized'}, status=401)
            
        new_category = request.POST.get('category')
        try:
            email_record = EmailRecord.objects.get(id=email_id, user_owner=user_email)
            email_record.category = new_category
            email_record.prediction_source = 'manual_override'
            email_record.save()
            return redirect(request.META.get('HTTP_REFERER', 'dashboard'))
        except EmailRecord.DoesNotExist:
            return JsonResponse({'error': 'Not found'}, status=404)
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def logout_view(request):
    request.session.flush()
    return redirect('login')
    
def search_emails_view(request):
    user_email = request.session.get('email')
    if not user_email:
        return redirect('login')
        
    query = request.GET.get('q', '').strip()
    if not query:
        return redirect('dashboard')
        
    error_msg = None
    try:
        matched_ids = search_emails(user_email, query, top_k=10)
    except Exception as e:
        matched_ids = []
        error_msg = "Search is temporarily unavailable (AI embeddings failed)."
        
    unsorted_emails = EmailRecord.objects.filter(message_id__in=matched_ids, user_owner=user_email)
    emails_dict = {email.message_id: email for email in unsorted_emails}
    emails = [emails_dict[mid] for mid in matched_ids if mid in emails_dict]
    
    all_emails = EmailRecord.objects.filter(user_owner=user_email)
    counts = {
        'total': all_emails.count(),
        'spam': all_emails.filter(category='Spam').count(),
        'placement': all_emails.filter(category='Placement').count(),
        'bill': all_emails.filter(category='Bill').count(),
        'personal': all_emails.filter(category='Personal').count(),
        'unclassified': all_emails.filter(category='Unclassified').count(),
    }
    
    latest_sync = SyncHistory.objects.filter(user_owner=user_email).order_by('-synced_at').first()

    return render(request, "mailer/Dashboard.html", {
        "emails": emails, 
        "counts": counts,
        "latest_sync": latest_sync,
        "search_query": query,
        "search_error": error_msg
    })