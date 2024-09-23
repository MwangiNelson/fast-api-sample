import asyncio

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
import aiosmtplib
import ssl
from decouple import config
from fastapi import HTTPException
from tenacity import retry, stop_after_attempt, wait_exponential
from urllib.parse import urlencode

from app.schemas import UserRole

# Load configuration settings securely
SENDER_EMAIL = config('SENDER_EMAIL')
SENDER_PASSWORD = config('SENDER_PASSWORD')
SMTP_SERVER = config('SMTP_SERVER')
SMTP_PORT = 465
DOMAIN = config('DOMAIN')

logger = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
async def send_email(recipient_email, recipient_name, subject, body) -> bool:
    """
    Sends an email to the specified recipient asynchronously.
    Args:
        recipient_email (str): The email address of the recipient.
        recipient_name (str): The name of the recipient.
        subject (str): The subject of the email.
        body (str): The body content of the email.
    Raises:
        HTTPException: If sending the email fails.
    """
    #set up the message with both plain text and html content
    message = MIMEMultipart("alternative")
    message["From"] = SENDER_EMAIL
    message["To"] = recipient_email
    message["Subject"] = subject

    #plain text content
    text = f"Hi {recipient_name},\n\n{body}\n\nRegards,\nAmua Sasa"
    part1 = MIMEText(text, "plain")

    #html content
    html = f"""\
    <html>
        <body>
            <p>Hi {recipient_name},<br>
               {body}<br>
               <br>Regards,<br>
               <strong>Amua Sasa</strong>
            </p>
        </body>
    </html>
    """
    part2 = MIMEText(html, "html")

    #attach both plain text and html content to the message
    message.attach(part1)
    message.attach(part2)

    try:
        async with aiosmtplib.SMTP(hostname=SMTP_SERVER, port=SMTP_PORT, use_tls=True) as smtp:
            await smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            await smtp.send_message(message)
        logger.info(f"Email sent successfully to {recipient_email}")
        return True

    except aiosmtplib.SMTPException as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send email to {recipient_email}: {e}")
    except HTTPException as e:
        logger.error(f"Failed to send email after retries: {e.detail}")
        raise HTTPException(status_code=500, detail=f"Failed to send email to {recipient_email}: {e}")
    except ssl.SSLError as e:
        logger.error(f"SSL error occurred while sending email to {recipient_email}: {e}")
        raise HTTPException(status_code=500, detail=f"An SSL error occurred while sending email to {recipient_email}: {e}")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending email to {recipient_email}: {e}")


async def send_confirmation_email(user) -> bool:
    """
    Sends a confirmation email to the user upon registration.
    Args:
        user (User): The user object containing user information.
    Raises:
        HTTPException: If sending the email fails after all retry attempts.
    """
    try:
        verification_url = f"{DOMAIN}/verify?{urlencode({'token': user.reset_code})}"

        # Determine if the user is a corporate admin based on their role
        if user.role.role_name == UserRole.CORPORATE_ADMIN.value:
            # Corporate admin-specific email content
            email_subject = "Welcome to Amua Sasa - Corporate Admin Registration"
            email_body = (
                f"Hello {user.fname},\n\n"
                f"Thank you for registering as a Corporate Admin with Amua Sasa.\n"
                f"Please verify your email address by clicking the link below:\n"
                f"{verification_url}\n\n"
                f"Or copy and paste the following link in your browser:\n"
                f"{verification_url}\n\n"
                f"After verification, log in to your admin panel to complete your corporate setup.\n"
                f"You'll be able to register your company details, submit required documents, "
                f"and manage your corporate account.\n\n"
                f"Thank you for choosing Amua Sasa!\n\n"
                f"Best regards,\n"
                f"Amua Sasa Team"
            )
        else:
            # Regular user email content
            email_subject = "Amua Sasa - Email Verification"
            email_body = (
                f"Welcome to Amua Sasa!\n"
                f"Please verify your email address by clicking the link below:\n"
                f"{verification_url}\n\n"
                f"Or copy and paste the following link in your browser:\n"
                f"{verification_url}\n\n"
                f"Thank you for choosing Amua Sasa!"
            )

        # Send the email using the common send_email function
        await send_email(user.email, user.fname, email_subject, email_body)
        logger.info(f"Confirmation email sent to {user.email}")
    
        return True
    
    except aiosmtplib.SMTPException as e:
        logger.error(f"Failed to send confirmation email to {user.email}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send confirmation email to {user.email}: {e}")
    
    except HTTPException as e:
        logger.error(f"Failed to send confirmation email after retries: {e.detail}")
        raise HTTPException(status_code=500, detail=f"Failed to send confirmation email to {user.email}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error while sending confirmation email: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending confirmation email to {user.email}: {e}")
    

async def send_notification_emails_to_admins(user, admins) -> bool:
    """
    Sends notification emails to all admin users when a new user registers.
    Args:
        user (User): The newly registered user.
        admins (list[User]): A list of admin users to notify.
    Raises:
        HTTPException: If an error occurs while sending emails after all retry attempts.
    """
    try:
        if not admins:
            logger.warning("No admins found to notify about the new user registration.")
            return

        admin_tasks = [
            send_email(
                admin.email,
                admin.fname,
                "New User Registration",
                f"A new user has registered: {user.fname} {user.lname} ({user.email}). Please verify this user."
            )
            for admin in admins
        ]

        await asyncio.gather(*admin_tasks)
        logger.info(f"Notification emails sent to {len(admins)} admins for new user registration: {user.email}")
        return True
    except HTTPException as e:
        logger.error(f"Failed to send notification emails to admins after retries: {e.detail}")
        raise HTTPException(status_code=500, detail="Failed to send notification emails to admins after retries.")
    except Exception as e:
        logger.error(f"Unexpected error while sending notification emails to admins: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending notification emails to admins: {e}")


async def send_reset_code_email(user) -> bool:
    """
    Sends a reset code email to the user for password recovery.
    Args:
        user (User): The user object containing user information.
    Raises:
        HTTPException: If sending the email fails after all retry attempts.
    """
    try:
        # Format the email content more clearly
        email_subject = "Amua Sasa - Password Reset Code"
        email_body = (
            f"We Heard you forgot your password. No worries!\n"
            f"Here is your reset code: {user.reset_code}\n\n"
            f"Please use this code to reset your password.\n\n"
            f"If you didn't request this, please ignore this email. or reach out to our support team.\n\n"
        )
        # Await the async email sending function
        await send_email(user.email, user.fname, email_subject, email_body)
        
        logger.info(f"Reset code email sent to {user.email}")
        return True
        

    except HTTPException as e:
        # If all retries fail, log and raise the HTTPException
        logger.error(f"Failed to send reset code email after retries: {e.detail}")
        raise HTTPException(status_code=500, detail=f"Failed to send reset code email to {user.email}")

    except Exception as e:
        # Capture unexpected errors
        logger.error(f"Unexpected error while sending reset code email: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending reset code email to {user.email}")