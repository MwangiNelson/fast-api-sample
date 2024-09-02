import asyncio
from concurrent.futures import ThreadPoolExecutor
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging
import smtplib
import ssl
from decouple import config
from fastapi import HTTPException
from tenacity import retry, stop_after_attempt, wait_exponential
from ..repositories.user_repository import UserRepo

# Load configuration settings securely
SENDER_EMAIL = config('SENDER_EMAIL')
SENDER_PASSWORD = config('SENDER_PASSWORD')
SMTP_SERVER = config('SMTP_SERVER')
SMTP_PORT = 465

logger = logging.getLogger(__name__)

# Create a ThreadPoolExecutor for asynchronous execution
executor = ThreadPoolExecutor()

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def send_email(recipient_email, recipient_name, subject, body):
    """
    Sends an email to the specified recipient.
    Args:
        recipient_email (str): The email address of the recipient.
        recipient_name (str): The name of the recipient.
        subject (str): The subject of the email.
        body (str): The body content of the email.
    Raises:
        HTTPException: If sending the email fails.
    """
    # Set up the message with both plain text and HTML content
    message = MIMEMultipart("alternative")
    message["From"] = SENDER_EMAIL
    message["To"] = recipient_email
    message["Subject"] = subject

    # Plain text content
    text = f"Hi {recipient_name},\n\n{body}\n\nRegards,\nAmua Sasa"
    part1 = MIMEText(text, "plain")

    # HTML content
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

    # Attach both plain and HTML parts to the message
    message.attach(part1)
    message.attach(part2)

    # Set up the SSL context
    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, recipient_email, message.as_string())
        logger.info(f"Email sent successfully to {recipient_email}")
    except smtplib.SMTPException as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send email to {recipient_email}: {e}")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending email to {recipient_email}: {e}")

async def async_send_email(*args, **kwargs):
    """
    Runs the send_email function asynchronously using ThreadPoolExecutor.
    """
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(executor, send_email, *args, **kwargs)

async def send_confirmation_email(user):
    """
    Sends a confirmation email to the user upon registration.
    Args:
        user (User): The user object containing user information.
    Raises:
        HTTPException: If sending the email fails after all retry attempts.
    """
    try:
        # Await the retry mechanism to handle its own retries
        await async_send_email(
            user.email,
            user.fname,
            "Registration Successful",
            "Thank you for registering. Please wait for verification."
        )
        logger.info(f"Confirmation email sent to {user.email}")

    except HTTPException as e:
        # If all retries fail, log and raise the HTTPException
        logger.error(f"Failed to send confirmation email after retries: {e.detail}")
        raise

    except Exception as e:
        # Capture unexpected errors
        logger.error(f"Unexpected error while sending confirmation email: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending confirmation email to {user.email}: {e}")



async def send_notification_emails_to_admins(user, admins):
    """
    Sends notification emails to all admin users when a new user registers.

    Args:
        user (User): The newly registered user.
        admins (list[User]): A list of admin users to notify.

    Raises:
        HTTPException: If an error occurs while sending emails after all retry attempts.
    
    Explanation:
        This function is primarily used to notify admin users when a new user registers. 
        It operates in a separate asynchronous task created using `asyncio.create_task` 
        to ensure that the email-sending process does not block the main application flow.

        Sending emails can involve significant delays due to network I/O, especially when 
        there are multiple admins to notify. By running this function in a separate task, 
        the main user registration process can proceed without waiting for all the emails 
        to be sent.

        The use of `asyncio.gather` allows multiple email-sending operations to run 
        concurrently, making the process efficient and fast. This approach improves the 
        overall performance and responsiveness of the application, especially in scenarios 
        with many admin recipients.
    """
    try:
        if not admins:
            logger.warning("No admins found to notify about the new user registration.")
            return

        # Prepare the email tasks for sending notifications
        admin_tasks = [
            async_send_email(
                admin.email,
                admin.fname,
                "New User Registration",
                f"A new user has registered: {user.fname} {user.lname} ({user.email}). Please verify this user."
            )
            for admin in admins
        ]

        # Use gather to run all email tasks asynchronously
        await asyncio.gather(*admin_tasks)
        logger.info(f"Notification emails sent to {len(admins)} admins for new user registration: {user.email}")

    except HTTPException as e:
        logger.error(f"Failed to send notification emails to admins after retries: {e.detail}")
        raise HTTPException(status_code=500, detail="Failed to send notification emails to admins after retries.")

    except Exception as e:
        logger.error(f"Unexpected error while sending notification emails to admins: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"An unexpected error occurred while sending notification emails to admins: {e}"
        )


async def send_reset_code_email(user):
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
        await async_send_email(user.email, user.fname, email_subject, email_body)
        
        logger.info(f"Reset code email sent to {user.email}")

    except HTTPException as e:
        # If all retries fail, log and raise the HTTPException
        logger.error(f"Failed to send reset code email after retries: {e.detail}")
        raise HTTPException(status_code=500, detail=f"Failed to send reset code email to {user.email}: {e}")

    except Exception as e:
        # Capture unexpected errors
        logger.error(f"Unexpected error while sending reset code email: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred while sending reset code email to {user.email}: {e}")