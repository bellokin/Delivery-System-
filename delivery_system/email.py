 
import os
import resend
from dotenv import load_dotenv
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.conf import settings

load_dotenv()

resend.api_key = os.getenv("RESEND_API_KEY")


def send_email(subject, body, to_email, from_email=None, html=False, fail_silently=False):
    try:
        from_email = from_email or getattr(settings, 'DEFAULT_FROM_EMAIL', 'neuralearnai.com')

        try:
            validate_email(from_email.split('<')[-1].strip('>') if '<' in from_email else from_email)
        except ValidationError as e:
            if not fail_silently:
                raise ValueError(f"Invalid from_email: {from_email}") from e
            return None

        if not to_email:
            if not fail_silently:
                raise ValueError("No recipient email provided")
            return None

        to_emails = [to_email] if isinstance(to_email, str) else to_email
        valid_emails = []

        for email in to_emails:
            try:
                validate_email(email)
                valid_emails.append(email)
            except ValidationError:
                if not fail_silently:
                    raise ValueError(f"Invalid recipient email: {email}")

        if not valid_emails:
            if not fail_silently:
                raise ValueError("No valid recipient emails")
            return None

        payload = {
            "from": from_email,
            "to": valid_emails,
            "subject": subject,
            "html" if html else "text": body,
        }

        result = resend.Emails.send(payload)
        print(f"✅ Email sent to {valid_emails}. Resend ID: {result['id']}")
        return result

    except Exception as e:
        print(f"❌ Error sending email: {str(e)}")
        if not fail_silently:
            raise
        return None

def send_password_reset_email(user, token):
    """Send password string reset token."""

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2>Password Reset Request</h2>

        <p>Hi {user.first_name},</p>

        <p>You requested a password reset for your account.</p>

        <p>Your reset token is:</p>

        <div style="
            background:#f5f5f5;
            padding:16px;
            border-radius:8px;
            font-size:18px;
            font-weight:bold;
            word-break:break-all;
        ">
            {token}
        </div>

        <p>This token expires in <strong>1 hour</strong>.</p>

        <p>Use this token when calling the password reset confirmation endpoint.</p>

        <hr>
        <small>Delivery Services Management System</small>
    </div>
    """

    return send_email(
        subject="Reset Your Password",
        body=html_body,
        to_email=user.email,
        html=True,
        fail_silently=False,
    )

def send_delivery_status_email(user, delivery, new_status):
    """Notify customer of delivery status change."""
    status_messages = {
        'accepted': 'A rider has accepted your delivery and is on their way to pick it up.',
        'picked_up': 'Your package has been picked up and is with the rider.',
        'in_transit': 'Your package is on its way to the destination.',
        'delivered': 'Your package has been successfully delivered! 🎉',
        'cancelled': 'Your delivery has been cancelled.',
        'failed': 'Unfortunately your delivery could not be completed.',
    }

    message = status_messages.get(new_status, f'Your delivery status updated to: {new_status}')
    status_label = new_status.replace('_', ' ').title()

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #333;">Delivery Update — {status_label}</h2>
        <p>Hi {user.first_name},</p>
        <p>{message}</p>
        <div style="background: #f5f5f5; padding: 16px; border-radius: 8px; margin: 16px 0;">
            <p><strong>From:</strong> {delivery.pickup_address}</p>
            <p><strong>To:</strong> {delivery.dropoff_address}</p>
            <p><strong>Receiver:</strong> {delivery.receiver_name}</p>
            <p><strong>Status:</strong> {status_label}</p>
        </div>
        <hr/>
        <small style="color: #999;">Delivery Services Management System</small>
    </div>
    """

    return send_email(
        subject=f"Delivery Update: {status_label}",
        body=html_body,
        to_email=user.email,
        html=True,
        fail_silently=True,  # Don't crash if email fails on status update
    )


def send_rider_approval_email(user, approved=True, reason=''):
    """Notify rider of approval/rejection."""
    if approved:
        subject = "🎉 Your Rider Application is Approved!"
        html_body = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #16a34a;">Application Approved!</h2>
            <p>Hi {user.first_name},</p>
            <p>Great news! Your rider application has been approved. You can now log in and start accepting deliveries.</p>
            <p>Make sure your availability is turned on to start receiving requests.</p>
            <hr/>
            <small style="color: #999;">Delivery Services Management System</small>
        </div>
        """
    else:
        subject = "Your Rider Application Status"
        html_body = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #dc2626;">Application Not Approved</h2>
            <p>Hi {user.first_name},</p>
            <p>Unfortunately your rider application was not approved at this time.</p>
            {f'<p><strong>Reason:</strong> {reason}</p>' if reason else ''}
            <p>You may reapply after addressing the issues mentioned above.</p>
            <hr/>
            <small style="color: #999;">Delivery Services Management System</small>
        </div>
        """

    return send_email(subject=subject, body=html_body, to_email=user.email, html=True, fail_silently=True)
 