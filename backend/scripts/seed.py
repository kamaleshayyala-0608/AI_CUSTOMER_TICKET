"""Seed data for development. Run with: python -m scripts.seed"""
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models import (
    Base, Role, User, Customer, Agent, TicketCategory, TicketPriority,
    TicketStatus, SLARule, KnowledgeDocument,
)
from app.services.auth_service import hash_password

ROLES = ["Administrator", "Manager", "Agent", "Customer"]
STATUSES = ["NEW", "ASSIGNED", "IN_PROGRESS", "PENDING", "RESOLVED", "CLOSED", "REOPENED", "ESCALATED"]
PRIORITIES = [("LOW", 1), ("MEDIUM", 2), ("HIGH", 3), ("CRITICAL", 4)]
CATEGORIES = ["Product Issue", "Technical Issue", "Billing", "Account", "Access/Login", "General Query", "Complaint", "Other"]

SLA_RULES = [
    ("CRITICAL", 15, 240, 30),
    ("HIGH", 60, 480, 120),
    ("MEDIUM", 240, 1440, 360),
    ("LOW", 480, 2880, 720),
]

# Comprehensive general customer support knowledge base
# Each article: (title, content, category, document_type, status)
KNOWLEDGE = [
    # ========================================================================
    # A. LOGIN AND ACCOUNT ACCESS
    # ========================================================================
    (
        "Unable to log in to account",
        """Issue: Unable to log in to your account.

Common symptoms:
- Login page returns an error after entering credentials
- Login button does nothing when clicked
- "Invalid credentials" message appears
- Login page keeps loading and never completes

Possible causes:
- Incorrect email address or password
- Caps Lock is enabled while typing password
- Account not yet activated
- Expired login session
- Browser cache or cookie issue
- Network connectivity problem

Step-by-step troubleshooting:
Step 1: Verify you are entering the correct registered email address. Check for typos.
Step 2: Check your password. Ensure Caps Lock is off and you are typing the correct characters.
Step 3: If you forgot your password, use the "Forgot Password" link on the login page.
Step 4: Refresh the login page and try again.
Step 5: Clear your browser cache and cookies, then restart the browser.
Step 6: Try logging in from a different supported browser or in private/incognito mode.
Step 7: Check your internet connection and ensure you can reach other websites.
Step 8: If you see a specific error message, note it down and share it with support.

Alternative solutions:
- Try logging in from a different device to confirm the issue is not device-specific.
- If you recently changed your password, make sure you are using the new one.

Expected result:
- You should be logged in and redirected to your account dashboard.

When human support is required:
- If your account is locked or disabled.
- If you do not receive the password reset email after multiple attempts.
- If you continue to receive "invalid credentials" despite using the correct email and password.

Search keywords: login, sign in, cannot log in, login not working, unable to access account, sign in failed, invalid credentials, login error""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Incorrect username or password",
        """Issue: Incorrect username or password error when logging in.

Common symptoms:
- "Invalid email or password" message after login attempt
- Password is not accepted even though you believe it is correct
- Login form rejects your credentials repeatedly

Possible causes:
- Wrong email address registered with the account
- Wrong password
- Caps Lock enabled
- Password was recently changed and you are using the old one
- Password contains special characters not being entered correctly

Step-by-step troubleshooting:
Step 1: Double-check the email address you are using matches the one registered with your account.
Step 2: Turn off Caps Lock and retype your password carefully.
Step 3: If you are unsure of your password, click "Forgot Password" to reset it.
Step 4: Check if you recently changed your password and use the new password.
Step 5: Try typing your password in a text editor first to verify it, then copy-paste it into the password field.
Step 6: Clear browser cache and try again.

Alternative solutions:
- Use the password reset feature if you cannot remember your password.
- Try logging in from a different browser.

Expected result:
- Successful login after entering correct credentials.

When human support is required:
- If you are certain your credentials are correct but still cannot log in.
- If you suspect your account has been compromised.

Search keywords: incorrect password, wrong password, password not accepted, invalid credentials, wrong email, login rejected""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Forgot password",
        """Issue: Forgot your account password and need to reset it.

Common symptoms:
- You do not remember your password
- You want to change your password for security reasons
- Login fails because you cannot recall the password

Possible causes:
- Forgotten password
- Infrequent login leading to forgotten credentials

Step-by-step troubleshooting:
Step 1: Go to the login page and click the "Forgot Password" link.
Step 2: Enter your registered email address in the password reset form.
Step 3: Submit the request and check your email inbox for a password reset link.
Step 4: Also check your spam or junk folder if you do not see the email.
Step 5: Click the reset link in the email and follow the instructions to create a new password.
Step 6: Use the new password to log in.

Alternative solutions:
- If you do not receive the reset email within 10 minutes, request it again.
- Ensure you are checking the email account associated with your support account.

Expected result:
- You receive a password reset email and can set a new password.

When human support is required:
- If you do not receive the reset email after multiple attempts.
- If you no longer have access to the registered email address.

Search keywords: forgot password, reset password, password reset, reset link, change password, new password""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Password reset email not received",
        """Issue: Password reset email was requested but not received.

Common symptoms:
- You requested a password reset but no email arrived
- Reset email does not appear in inbox or spam folder
- Reset link expired before you received it

Possible causes:
- Email sent to spam or junk folder
- Incorrect email address used for reset request
- Email server delay
- Blocked by email provider filters

Step-by-step troubleshooting:
Step 1: Check your email inbox, including spam and junk folders, for the reset email.
Step 2: Verify you used the correct registered email address when requesting the reset.
Step 3: Wait a few minutes as email delivery can sometimes be delayed.
Step 4: Request the password reset again from the login page.
Step 5: Add the support email domain to your safe senders list and request again.
Step 6: Try using a different email client or webmail interface to check for the email.

Alternative solutions:
- If you have multiple email accounts, check each one in case you registered with a different address.
- Contact support if you no longer have access to the registered email.

Expected result:
- You receive the password reset email and can proceed with resetting your password.

When human support is required:
- If you never receive the reset email after multiple requests.
- If you no longer have access to the registered email address.

Search keywords: reset email not received, password reset email, forgot password email, reset link missing, email not arriving""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "OTP not received",
        """Issue: One-time password (OTP) code not received for login or verification.

Common symptoms:
- OTP code does not arrive via email or SMS
- OTP arrives after it has already expired
- "OTP not received" error on verification screen

Possible causes:
- Network delay in message delivery
- Incorrect phone number or email on file
- OTP blocked by spam filters
- Poor mobile signal for SMS delivery

Step-by-step troubleshooting:
Step 1: Request a new OTP by clicking "Resend OTP" on the verification screen.
Step 2: Wait at least 1-2 minutes before requesting again to avoid rate limiting.
Step 3: Check your email spam folder if OTP is sent via email.
Step 4: Verify the phone number or email address on your account is correct.
Step 5: Ensure your mobile device has signal and can receive SMS messages.
Step 6: Check if you have any SMS blocking or filtering apps active.

Alternative solutions:
- Try using email-based OTP instead of SMS if available.
- Use an alternative verification method if offered.

Expected result:
- You receive a valid OTP code and can complete verification.

When human support is required:
- If OTP never arrives after multiple resend attempts.
- If you no longer have access to the phone number or email on file.

Search keywords: OTP, one-time password, verification code, OTP not received, resend OTP, verification failed""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Account temporarily locked",
        """Issue: Account is temporarily locked due to multiple failed login attempts.

Common symptoms:
- "Account locked" or "too many attempts" message after login
- Unable to log in even with correct credentials after several failures
- Temporary lockout notice displayed

Possible causes:
- Multiple failed login attempts triggered security lockout
- Automated login attempts detected
- Suspicious activity on the account

Step-by-step troubleshooting:
Step 1: Wait 15-30 minutes before attempting to log in again. The lock is temporary.
Step 2: Use the "Forgot Password" feature to reset your password while waiting.
Step 3: Ensure you enter the correct credentials after the lock period expires.
Step 4: Clear browser cache and cookies before retrying.

Alternative solutions:
- Try logging in from a different network or device after the lock period.

Expected result:
- Account unlocks automatically after the temporary lock period and you can log in.

When human support is required:
- If the account remains locked after the stated lock period.
- If you did not make the failed login attempts and suspect unauthorized access.

Search keywords: account locked, locked account, too many attempts, login blocked, account temporarily disabled""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Account not activated",
        """Issue: Account has not been activated after registration.

Common symptoms:
- "Account not activated" message when trying to log in
- Unable to access account features after registering
- Activation email not received or not acted upon

Possible causes:
- Activation link in email was not clicked
- Activation email was not received
- Registration process was not completed

Step-by-step troubleshooting:
Step 1: Check your email inbox for the account activation email sent during registration.
Step 2: Check spam and junk folders for the activation email.
Step 3: Click the activation link in the email to activate your account.
Step 4: If you cannot find the email, request a new activation email from the login page.
Step 5: Ensure you used the correct email address during registration.

Alternative solutions:
- Try registering again if the original registration did not complete.

Expected result:
- Account is activated and you can log in normally.

When human support is required:
- If you never received the activation email after multiple requests.
- If you no longer have access to the email used for registration.

Search keywords: account not activated, activate account, activation email, registration incomplete, account activation""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Registered email not recognized",
        """Issue: The system does not recognize your registered email address.

Common symptoms:
- "Email not found" or "no account with this email" error
- Password reset says email is not in the system
- Login fails with unknown email message

Possible causes:
- Typo in the email address
- Registered with a different email address
- Account was deleted or deactivated
- Using a work email that no longer exists

Step-by-step troubleshooting:
Step 1: Check for typos in your email address (e.g., @gmial.com instead of @gmail.com).
Step 2: Try other email addresses you might have used during registration.
Step 3: Check if you have a confirmation email from when you first signed up.
Step 4: Verify you are not using an old or deactivated email address.

Alternative solutions:
- If you find the correct email, use it to log in or reset your password.
- Register a new account if the original cannot be recovered.

Expected result:
- You identify the correct email address associated with your account.

When human support is required:
- If you cannot determine which email was used for registration.
- If you believe your account was incorrectly deleted.

Search keywords: email not recognized, email not found, unknown email, wrong email, account not found""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Login page continuously loading",
        """Issue: Login page keeps loading and never completes.

Common symptoms:
- Login spinner or loading indicator never stops
- Page appears stuck on the login screen
- Clicking login does not produce any result

Possible causes:
- Slow or unstable internet connection
- Browser extension blocking the login request
- Server-side issue
- Outdated browser cache

Step-by-step troubleshooting:
Step 1: Check your internet connection by visiting another website.
Step 2: Refresh the login page and wait briefly.
Step 3: Disable browser extensions (especially ad blockers or password managers) and try again.
Step 4: Clear your browser cache and cookies.
Step 5: Try a different browser or private/incognito window.
Step 6: Restart your browser and try again.

Alternative solutions:
- Try accessing from a different network (e.g., mobile hotspot instead of Wi-Fi).

Expected result:
- Login page loads completely and accepts your credentials.

When human support is required:
- If the issue persists across multiple browsers and networks.
- If you receive a server error message.

Search keywords: login page loading, page stuck, login spinner, login not responding, page freeze""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Login session expired",
        """Issue: Login session has expired and you need to sign in again.

Common symptoms:
- "Session expired" message when using the application
- Automatically redirected to the login page while using the app
- Actions fail with authentication error

Possible causes:
- Period of inactivity caused session timeout
- Security policy requiring re-authentication
- Browser closed or cleared session cookies

Step-by-step troubleshooting:
Step 1: Click the login button or link to return to the login page.
Step 2: Enter your email and password to sign in again.
Step 3: After logging in, continue from where you left off.
Step 4: Avoid leaving the application idle for long periods to prevent session expiry.

Alternative solutions:
- Enable "Remember me" if available to extend session duration.

Expected result:
- You are logged back in and can continue using the application.

When human support is required:
- If sessions expire immediately after login (possible account or cookie issue).

Search keywords: session expired, session timeout, sign in again, re-authenticate, login again""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Unable to log in from a new device",
        """Issue: Cannot log in from a new or different device.

Common symptoms:
- Login works on one device but not another
- "New device" or "unrecognized device" verification required
- Additional security verification triggered

Possible causes:
- Security feature requiring verification for new devices
- Device not recognized by the system
- Additional authentication step needed

Step-by-step troubleshooting:
Step 1: Complete any additional verification prompted (email confirmation, OTP, etc.).
Step 2: Check your email for a "new device login" notification and approve it if required.
Step 3: Ensure you are entering the correct credentials on the new device.
Step 4: Use a supported browser on the new device.
Step 5: Clear browser cache on the new device and try again.

Alternative solutions:
- Log in from a previously trusted device first, then add the new device.

Expected result:
- You complete device verification and can log in from the new device.

When human support is required:
- If you do not receive the new device verification email.
- If you cannot complete the additional verification steps.

Search keywords: new device login, unrecognized device, device verification, login from another device, new phone login""",
        "Access/Login", "Troubleshooting", "APPROVED"
    ),
    (
        "Account access denied",
        """Issue: Account access is denied or restricted.

Common symptoms:
- "Access denied" message when trying to log in or use features
- Account shows as disabled or suspended
- Certain features are unavailable

Possible causes:
- Account suspended due to policy violation
- Account disabled by administrator
- Payment or subscription issue affecting access
- Geographic restriction

Step-by-step troubleshooting:
Step 1: Check for any email notifications explaining why access was denied.
Step 2: Verify your account status in your profile settings if accessible.
Step 3: If the issue is related to payment, resolve any outstanding balance.
Step 4: Contact support to understand the reason for access denial.

Alternative solutions:
- If access is temporarily denied, wait and try again later as instructed.

Expected result:
- Access is restored or you understand the reason and next steps.

When human support is required:
- Always contact support when account access is denied, as this requires administrator review.

Search keywords: access denied, account disabled, account suspended, cannot access account, access restricted""",
        "Account", "Troubleshooting", "APPROVED"
    ),

    # ========================================================================
    # B. ACCOUNT MANAGEMENT
    # ========================================================================
    (
        "Unable to register",
        """Issue: Cannot create a new account.

Common symptoms:
- Registration form does not submit
- Error message after clicking register
- Registration page refreshes without creating account

Possible causes:
- Required fields missing or incomplete
- Email already registered with another account
- Password does not meet requirements
- Terms and conditions not accepted
- Network issue during submission

Step-by-step troubleshooting:
Step 1: Fill in all required fields (name, email, password, etc.).
Step 2: Ensure your password meets the requirements (length, special characters, etc.).
Step 3: Confirm you are not using an email already registered with another account.
Step 4: Accept the terms and conditions or privacy policy if required.
Step 5: Click the register/submit button once and wait for confirmation.
Step 6: Check your email for a registration confirmation message.
Step 7: Try a different browser if the form still does not submit.

Alternative solutions:
- If your email is already registered, use the login page instead of registering again.
- Use the "Forgot Password" feature if you already have an account.

Expected result:
- Account is created and you receive a confirmation email.

When human support is required:
- If registration repeatedly fails despite correct information.
- If you believe your email was incorrectly blocked from registration.

Search keywords: cannot register, registration failed, sign up, create account, register account""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Email verification problems",
        """Issue: Email verification link not working or not received.

Common symptoms:
- Verification email not received after registration
- Verification link expired or invalid
- Clicking verification link leads to error page

Possible causes:
- Email in spam or junk folder
- Link expired due to delay in clicking
- Typo in email address during registration
- Email provider blocking the message

Step-by-step troubleshooting:
Step 1: Check your email inbox and spam folder for the verification message.
Step 2: Request a new verification email from the login or account page.
Step 3: Verify you entered the correct email address during registration.
Step 4: Click the verification link promptly as links may expire.
Step 5: Add the sender to your safe senders list and request a new email.

Alternative solutions:
- Try accessing the verification email from a different email client.

Expected result:
- Email is verified and account is fully activated.

When human support is required:
- If verification email never arrives after multiple requests.
- If verification link consistently shows as invalid or expired.

Search keywords: email verification, verify email, verification link, email not verified, confirmation email""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Profile update problems",
        """Issue: Cannot update account profile information.

Common symptoms:
- Save button does not work on profile page
- Changes not reflected after saving
- Error when updating profile details

Possible causes:
- Invalid format for phone number or other fields
- Required fields left empty
- Network issue during save
- Browser issue

Step-by-step troubleshooting:
Step 1: Review all fields for errors or invalid formats.
Step 2: Ensure required fields are completed.
Step 3: Click Save or Update and wait for confirmation message.
Step 4: Refresh the page to verify changes were saved.
Step 5: Clear browser cache and try again.
Step 6: Try a different browser.

Alternative solutions:
- Update one field at a time to identify which field causes the error.

Expected result:
- Profile information is updated and changes are saved.

When human support is required:
- If profile updates consistently fail despite correct information.
- If you need to change information that requires verification (e.g., legal name).

Search keywords: profile update, edit profile, save profile, profile changes not saving, update account details""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Account activation issues",
        """Issue: Problems activating your account after registration.

Common symptoms:
- Account remains inactive after clicking activation link
- Activation link leads to error page
- "Account not active" message when logging in

Possible causes:
- Activation link expired
- Link clicked multiple times
- Account activation already completed
- Technical issue with activation process

Step-by-step troubleshooting:
Step 1: Check if you can already log in (account may already be activated).
Step 2: Request a new activation email if the original link expired.
Step 3: Click the activation link only once to avoid duplicate processing.
Step 4: Check your email for activation confirmation.
Step 5: Clear browser cache and try the link again.

Alternative solutions:
- Try the activation link from a different browser or device.

Expected result:
- Account status changes to active and you can log in.

When human support is required:
- If activation email never arrives.
- If activation link consistently fails despite multiple attempts.

Search keywords: account activation, activate account, activation failed, account not active, activation link""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Changing registered email",
        """Issue: Need to change the email address registered with your account.

Common symptoms:
- Want to update to a new email address
- No longer have access to old email
- Need to receive communications at a different address

Possible causes:
- Changed email provider
- Old email address deactivated
- Privacy or security preference

Step-by-step troubleshooting:
Step 1: Log in to your account with your current credentials.
Step 2: Go to Account Settings or Profile section.
Step 3: Look for "Email" or "Contact Information" option.
Step 4: Enter your new email address and save changes.
Step 5: Verify the new email address if a verification email is sent.
Step 6: Check both old and new email inboxes for confirmation messages.

Alternative solutions:
- If you cannot log in with the old email, use account recovery options.
- Contact support if you no longer have access to the old email.

Expected result:
- Your registered email is updated to the new address.

When human support is required:
- If you cannot access the old email to verify the change.
- If email change requires identity verification for security reasons.

Search keywords: change email, update email, registered email, email address change, update contact email""",
        "Account", "Troubleshooting", "APPROVED"
    ),
    (
        "Account deactivation",
        """Issue: How to deactivate or close your account.

Common symptoms:
- Want to permanently close your account
- No longer want to use the service
- Need to remove personal data

Possible causes:
- No longer need the service
- Privacy concerns
- Switching to a different provider

Step-by-step troubleshooting:
Step 1: Log in to your account.
Step 2: Go to Account Settings or Account Management.
Step 3: Look for "Deactivate Account", "Close Account", or "Delete Account" option.
Step 4: Follow the on-screen instructions to confirm deactivation.
Step 5: Check your email for a deactivation confirmation.
Step 6: Understand that deactivation may be irreversible and data may be retained per policy.

Alternative solutions:
- If you cannot find the deactivation option, contact support for assistance.
- Consider temporarily disabling instead of permanent deletion if available.

Expected result:
- Account is deactivated and you receive confirmation.

When human support is required:
- If you cannot locate the account deactivation option.
- If you need help with data deletion requests.

Search keywords: deactivate account, close account, delete account, remove account, cancel account""",
        "Account", "Troubleshooting", "APPROVED"
    ),

    # ========================================================================
    # C. PAYMENT AND BILLING
    # ========================================================================
    (
        "Payment failed",
        """Issue: Payment transaction did not complete successfully.

Common symptoms:
- Payment error message during checkout
- Order not placed despite payment attempt
- "Payment declined" or "transaction failed" notification

Possible causes:
- Insufficient funds in account
- Card expired or blocked
- Incorrect card details entered
- Bank declined the transaction
- Network issue during payment processing

Step-by-step troubleshooting:
Step 1: Check your payment method details (card number, expiry, CVV) for accuracy.
Step 2: Verify you have sufficient funds or credit limit.
Step 3: Ensure your card is not expired and is enabled for online transactions.
Step 4: Contact your bank to confirm they did not block the transaction.
Step 5: Try a different payment method if available.
Step 6: Wait a few minutes and retry the payment.

Alternative solutions:
- Use a different card or payment method.
- Try the payment from a different browser or device.

Expected result:
- Payment is processed and order is confirmed.

When human support is required:
- If you were charged but the payment still shows as failed.
- If multiple payment methods fail despite sufficient funds.
- If you need a refund for a failed transaction.

IMPORTANT: Do not repeat a payment if you believe you may have already been charged. Contact support first to verify.

Search keywords: payment failed, payment declined, transaction failed, checkout error, card declined, payment error""",
        "Billing", "Troubleshooting", "APPROVED"
    ),
    (
        "Amount deducted but transaction failed",
        """Issue: Money was deducted from your account but the transaction shows as failed.

Common symptoms:
- Bank or card statement shows a charge
- Order or service was not activated
- Payment status shows failed despite deduction

Possible causes:
- Authorization hold that will be released
- Transaction processed on provider side but failed on merchant side
- Duplicate authorization attempts
- Network interruption during payment confirmation

Step-by-step troubleshooting:
Step 1: Do not immediately retry the payment.
Step 2: Check your order or transaction history for the payment status.
Step 3: Wait 3-5 business days for authorization holds to be automatically released.
Step 4: Check your bank statement to see if the charge is pending or completed.
Step 5: If the charge is completed but no service was received, gather evidence (screenshots, transaction IDs).
Step 6: Contact support with transaction details to request investigation and refund.

Alternative solutions:
- Use a different payment method for future transactions.

Expected result:
- Authorization hold is released, or a refund is issued for the failed transaction.

When human support is required:
- Always contact support when money is deducted but service is not received, as this requires manual investigation.

Search keywords: amount deducted, payment charged but failed, transaction failed money taken, double charged, unauthorized charge""",
        "Billing", "Troubleshooting", "APPROVED"
    ),
    (
        "Duplicate payment",
        """Issue: You were charged twice for the same transaction.

Common symptoms:
- Two identical charges on your statement
- Same order appears twice in your history
- Payment confirmation received for both charges

Possible causes:
- Accidental double submission of payment
- Page refresh during payment processing
- System error creating duplicate transaction

Step-by-step troubleshooting:
Step 1: Check your transaction history to confirm the duplicate charge.
Step 2: Note the transaction IDs, dates, and amounts for both charges.
Step 3: Do not attempt any further payments for the same order.
Step 4: Contact support with the duplicate transaction details to request a refund for the extra charge.

Alternative solutions:
- Check if one charge is a pending authorization that will be released automatically.

Expected result:
- Duplicate charge is refunded and only one valid charge remains.

When human support is required:
- Always contact support for duplicate payment issues, as refunds require manual processing.

Search keywords: duplicate payment, charged twice, double charge, same transaction twice, extra charge""",
        "Billing", "Troubleshooting", "APPROVED"
    ),
    (
        "Refund not received",
        """Issue: Approved refund has not appeared in your account.

Common symptoms:
- Support confirmed a refund but money has not arrived
- Refund status shows processed but no funds received
- Waiting longer than expected for refund

Possible causes:
- Bank processing time for refunds
- Refund sent to a different account or card
- Refund not actually processed despite confirmation
- Card used for original purchase is expired or closed

Step-by-step troubleshooting:
Step 1: Check the refund confirmation email for the expected timeline and reference number.
Step 2: Allow 5-10 business days for the refund to appear, depending on your bank.
Step 3: Verify the refund was sent to the same account or card used for the original payment.
Step 4: Check with your bank if they can see a pending refund.
Step 5: Contact support with your refund reference number if the timeline has passed.

Alternative solutions:
- If the original card is expired, the refund may go to your bank account instead.

Expected result:
- Refund amount appears in your account.

When human support is required:
- If the refund timeline has passed and funds have not arrived.
- If you need to confirm the refund destination account.

Search keywords: refund not received, refund missing, money back, refund delay, refund status""",
        "Billing", "Troubleshooting", "APPROVED"
    ),
    (
        "Invoice not generated",
        """Issue: Invoice was not generated or received after payment.

Common symptoms:
- No invoice email after completing payment
- Invoice missing from account portal
- Need invoice for expense reimbursement

Possible causes:
- Invoice generation delay
- Email not delivered (spam filter)
- Invoice not automatically generated for certain payment types
- Billing email address incorrect

Step-by-step troubleshooting:
Step 1: Check your email inbox and spam folder for the invoice.
Step 2: Log in to your account and check the Billing or Invoices section.
Step 3: Verify your billing email address is correct in account settings.
Step 4: Request an invoice from support if you cannot find it.
Step 5: Provide the transaction date and payment amount when requesting.

Alternative solutions:
- Use the payment confirmation email as temporary proof of payment.

Expected result:
- You receive or can download your invoice.

When human support is required:
- If invoice cannot be found in the portal or email.
- If you need an invoice urgently for reimbursement.

Search keywords: invoice not received, missing invoice, billing invoice, download invoice, invoice email""",
        "Billing", "Troubleshooting", "APPROVED"
    ),
    (
        "Payment processing indefinitely",
        """Issue: Payment appears to be processing but never completes.

Common symptoms:
- Payment spinner or "processing" message never ends
- Order stuck in "payment processing" status
- No confirmation or error after extended waiting

Possible causes:
- Payment gateway delay
- Network interruption during processing
- Browser issue preventing completion
- Server-side processing issue

Step-by-step troubleshooting:
Step 1: Wait up to 5 minutes for the payment to complete.
Step 2: Do not refresh or close the page during processing, as this may cause duplicate charges.
Step 3: Check your email for any payment confirmation or failure message.
Step 4: Check your order history to see if the order was created despite the processing message.
Step 5: If no confirmation after 5 minutes, refresh the page and check order status.
Step 6: If the order exists, the payment may have succeeded. If not, try a different payment method.

Alternative solutions:
- Try a different payment method or card.

Expected result:
- Payment completes and order is confirmed, or payment fails with a clear error message.

When human support is required:
- If payment remains stuck in processing for an extended period.
- If you are unsure whether a charge was made.

IMPORTANT: Do not repeat the payment if you are unsure whether the first attempt was charged. Contact support first.

Search keywords: payment processing, payment stuck, payment pending, order processing, payment in progress""",
        "Billing", "Troubleshooting", "APPROVED"
    ),

    # ========================================================================
    # D. PRODUCT SUPPORT
    # ========================================================================
    (
        "Product not turning on",
        """Issue: Product will not power on.

Common symptoms:
- No response when pressing power button
- No lights or indicators on the device
- Device appears completely dead

Possible causes:
- Power cable not connected properly
- Power outlet not working
- Battery drained (for battery-powered devices)
- Power switch in off position
- Faulty power adapter or cable
- Internal hardware issue

Step-by-step troubleshooting:
Step 1: Check that the power cable is firmly connected to both the device and the power outlet.
Step 2: Verify the power outlet works by plugging in another device.
Step 3: Check that any power switch on the device is in the "on" position.
Step 4: For battery-powered devices, charge the battery for at least 30 minutes before trying again.
Step 5: Try a different power outlet.
Step 6: Try a different compatible power adapter or cable if available.
Step 7: Press and hold the power button for 10-15 seconds to attempt a hard reset.

Alternative solutions:
- Try connecting the device to a different power source (e.g., different wall socket).

Expected result:
- Device powers on and indicators light up.

When human support is required:
- If the device still does not turn on after checking power connections and trying different outlets/adapters.
- If there are signs of physical damage to the device or power cable.

Search keywords: product not turning on, device won't start, no power, dead device, power on issue""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product not responding",
        """Issue: Product is on but not responding to input.

Common symptoms:
- Buttons or touchscreen do not respond
- Device freezes during use
- Remote control does not work
- Device appears stuck on one screen

Possible causes:
- Software freeze or crash
- Low battery
- Overheating
- Temporary glitch
- Input method not paired or connected

Step-by-step troubleshooting:
Step 1: Wait a few moments to see if the device recovers on its own.
Step 2: Try restarting the device by turning it off and on again.
Step 3: For touchscreen devices, clean the screen and ensure your hands are dry.
Step 4: Check battery level and charge if low.
Step 5: For remote-controlled products, replace the remote batteries.
Step 6: Ensure you are within range and pointing the remote correctly.
Step 7: Perform a soft reset (unplug and replug, or remove and reinsert battery).

Alternative solutions:
- Try using the device's physical buttons instead of remote, or vice versa.

Expected result:
- Device responds to input normally.

When human support is required:
- If the device frequently freezes or becomes unresponsive.
- If restarting does not resolve the issue.

Search keywords: product not responding, frozen device, unresponsive, device freeze, not responding to input""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product setup issues",
        """Issue: Problems setting up a new product for the first time.

Common symptoms:
- Setup wizard does not start
- Product not detected during setup
- Setup process fails or errors out
- Cannot connect product to app or network

Possible causes:
- Incomplete or missing setup steps
- Product not in pairing/setup mode
- Network compatibility issue
- App not installed or outdated
- Bluetooth or Wi-Fi not enabled on phone

Step-by-step troubleshooting:
Step 1: Follow the setup guide included with the product step by step.
Step 2: Ensure the product is in setup/pairing mode (check indicator lights).
Step 3: Install the latest version of the companion app from your app store.
Step 4: Enable Bluetooth and Wi-Fi on your phone or tablet.
Step 5: Ensure your mobile device is on the same Wi-Fi network as the product (if applicable).
Step 6: Restart both the product and your mobile device, then retry setup.
Step 7: Check that your Wi-Fi network uses 2.4GHz if the product only supports that band.

Alternative solutions:
- Try setup with a different mobile device.
- Reset the product to factory settings and start setup from the beginning.

Expected result:
- Product is set up and connected to your app or network.

When human support is required:
- If setup fails repeatedly despite following all steps.
- If the product is not detected by any device.

Search keywords: product setup, set up new device, installation, pairing, product not detected, setup failed""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product configuration problems",
        """Issue: Cannot configure product settings or preferences.

Common symptoms:
- Settings do not save
- Configuration option not available
- Error when changing product settings
- App cannot connect to product for configuration

Possible causes:
- Product not connected to network or app
- Incorrect settings selected
- Firmware update needed
- Permission or access issue in app
- Temporary connection loss

Step-by-step troubleshooting:
Step 1: Ensure the product is powered on and connected to your app/network.
Step 2: Check that you have the necessary permissions to change settings.
Step 3: Verify you are selecting the correct configuration option.
Step 4: Save changes after modifying settings.
Step 5: Restart the product and retry configuration.
Step 6: Check for firmware updates for the product.

Alternative solutions:
- Reset product settings to default and reconfigure from scratch.

Expected result:
- Product settings are updated and saved successfully.

When human support is required:
- If settings consistently fail to save.
- If configuration options are missing that should be available.

Search keywords: product configuration, settings not saving, configure device, product settings, setup options""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product showing unexpected errors",
        """Issue: Product displays error codes or messages.

Common symptoms:
- Error code on display screen
- Error message in companion app
- Blinking indicator lights in error pattern
- Product stops working and shows error

Possible causes:
- Specific fault condition detected by product
- Missing consumable or component
- Maintenance required
- Sensor or hardware issue
- Firmware bug

Step-by-step troubleshooting:
Step 1: Note the exact error code or message displayed.
Step 2: Check the product manual or help section for the meaning of the error code.
Step 3: Follow any recommended actions shown with the error (e.g., "clean filter", "add water").
Step 4: Restart the product to see if the error clears.
Step 5: Check for obvious issues (empty tank, open door, missing part).
Step 6: Look for firmware updates that may address the error.

Alternative solutions:
- Perform a factory reset if the error persists after basic troubleshooting.

Expected result:
- Error clears and product resumes normal operation.

When human support is required:
- If the error code is not documented in the manual.
- If the error persists after restarting and following recommended actions.
- If the error indicates a hardware failure.

Search keywords: error code, error message, product error, fault code, unexpected error, blinking lights""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product malfunction",
        """Issue: Product is not working as expected or is malfunctioning.

Common symptoms:
- Product performs incorrectly
- Features not working properly
- Unexpected behavior during operation
- Product stops mid-operation

Possible causes:
- Incorrect usage or settings
- Obstruction or blockage
- Worn or damaged component
- Software bug
- Power fluctuation

Step-by-step troubleshooting:
Step 1: Review the product manual to confirm correct usage.
Step 2: Check for any obstructions (dust, debris, objects blocking vents or moving parts).
Step 3: Verify all components are properly attached and secured.
Step 4: Restart the product.
Step 5: Check for firmware updates.
Step 6: Ensure the product is operating in appropriate conditions (temperature, humidity, surface).

Alternative solutions:
- Try the product on a different power circuit to rule out power issues.

Expected result:
- Product operates correctly according to specifications.

When human support is required:
- If malfunction persists after basic troubleshooting.
- If there are signs of physical damage or component failure.
- If product makes unusual noises, smells, or overheats.

Search keywords: product malfunction, not working correctly, broken product, device malfunction, product defect""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product performance issues",
        """Issue: Product is working but not performing well.

Common symptoms:
- Slow operation
- Reduced output quality
- Takes longer than usual to complete tasks
- Frequent pauses or interruptions

Possible causes:
- Product needs maintenance or cleaning
- Consumables running low or empty
- Incorrect settings for the task
- Overheating causing throttling
- Older firmware version

Step-by-step troubleshooting:
Step 1: Clean the product according to the maintenance schedule in the manual.
Step 2: Check and replace consumables (filters, cartridges, etc.) if needed.
Step 3: Verify settings are appropriate for the task you are performing.
Step 4: Allow the product to cool down if it feels hot.
Step 5: Check for and install firmware updates.
Step 6: Restart the product and retry.

Alternative solutions:
- Reduce the workload or complexity of the task to test if performance improves.

Expected result:
- Product operates at normal speed and quality.

When human support is required:
- If performance does not improve after maintenance and settings adjustment.
- If product is consistently slower than specified performance.

Search keywords: product performance, slow performance, poor quality, performance issue, device slow""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Product maintenance questions",
        """Issue: General questions about maintaining your product.

Common symptoms:
- How often to clean or service the product
- What maintenance tasks are required
- When to replace consumables
- How to extend product lifespan

Possible causes:
- Routine maintenance needed
- Lack of maintenance causing reduced performance
- Unclear maintenance schedule

Step-by-step troubleshooting:
Step 1: Refer to the product manual for the recommended maintenance schedule.
Step 2: Clean the product regularly as specified (dust, filters, surfaces).
Step 3: Replace consumables (filters, cartridges, batteries) at recommended intervals.
Step 4: Store the product properly when not in use.
Step 5: Check for firmware updates periodically.
Step 6: Schedule professional servicing if recommended by the manufacturer.

Alternative solutions:
- Contact support for model-specific maintenance recommendations.

Expected result:
- You understand how to maintain your product properly.

When human support is required:
- If you need clarification on maintenance procedures for your specific model.
- If maintenance requires specialized tools or expertise.

Search keywords: product maintenance, how to clean, maintenance schedule, replace filters, product care, servicing""",
        "Product Issue", "Troubleshooting", "APPROVED"
    ),

    # ========================================================================
    # E. APPLICATION AND TECHNICAL ISSUES
    # ========================================================================
    (
        "Application not loading",
        """Issue: Application or website does not load.

Common symptoms:
- Blank or white screen when opening the app
- App crashes immediately on opening
- Website shows loading error or does not respond
- App stuck on splash screen

Possible causes:
- Internet connection problem
- Browser compatibility issue
- Outdated app version
- Corrupted app cache
- Server outage
- Device compatibility issue

Step-by-step troubleshooting:
Step 1: Check your internet connection by visiting another website or app.
Step 2: Refresh the page or restart the app.
Step 3: Clear your browser cache and cookies, or clear the app cache.
Step 4: Update the app to the latest version from your app store.
Step 5: Try a different browser or device.
Step 6: Restart your device.
Step 7: Check if there is a known service outage by visiting the status page or contacting support.

Alternative solutions:
- Use the web version of the app if you normally use the mobile app, or vice versa.

Expected result:
- Application loads and is usable.

When human support is required:
- If the app does not load on any device or browser.
- If there is a confirmed server-side outage.

Search keywords: app not loading, application won't open, website not loading, app crash, app not responding""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Application crashing",
        """Issue: Application closes unexpectedly or crashes during use.

Common symptoms:
- App closes without warning
- App returns to home screen while using it
- Error message before app closes
- Frequent crashes during specific actions

Possible causes:
- Outdated app version
- Insufficient device memory or storage
- Conflicting app or software
- Corrupted app data
- Operating system compatibility issue

Step-by-step troubleshooting:
Step 1: Update the app to the latest version.
Step 2: Restart your device.
Step 3: Free up storage space on your device.
Step 4: Close other apps running in the background.
Step 5: Clear the app cache and data (note: you may need to log in again).
Step 6: Uninstall and reinstall the app.
Step 7: Check for operating system updates.

Alternative solutions:
- Try using the web version if the mobile app continues to crash.

Expected result:
- App runs without crashing.

When human support is required:
- If crashes continue after reinstalling and updating.
- If crashes happen only during specific actions (note what triggers them for support).

Search keywords: app crashing, application crash, app closes, app keeps stopping, application error""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Page not responding",
        """Issue: A page in the application becomes unresponsive.

Common symptoms:
- Page freezes and does not react to clicks
- "Page not responding" browser message
- Buttons and links do not work on a specific page
- Page becomes slow and then stops responding

Possible causes:
- Browser issue or extension conflict
- Page content too large or complex
- Temporary network interruption
- JavaScript error on the page
- Insufficient device memory

Step-by-step troubleshooting:
Step 1: Refresh the page.
Step 2: Close other browser tabs to free up memory.
Step 3: Disable browser extensions and try again.
Step 4: Clear browser cache and cookies.
Step 5: Try a different browser.
Step 6: Restart your device.
Step 7: Check your internet connection.

Alternative solutions:
- Try accessing the application from a different device.

Expected result:
- Page responds normally to interactions.

When human support is required:
- If a specific page consistently becomes unresponsive across browsers.
- If the issue is related to a particular feature or action.

Search keywords: page not responding, page frozen, unresponsive page, page freeze, browser not responding""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Buttons not working",
        """Issue: Buttons or interactive elements do not respond when clicked.

Common symptoms:
- Clicking a button does nothing
- Links do not navigate
- Form submit buttons do not work
- Interactive elements appear greyed out

Possible causes:
- Page not fully loaded
- JavaScript error
- Browser extension blocking interactions
- Element overlapped by another element
- Touch target too small on mobile

Step-by-step troubleshooting:
Step 1: Wait for the page to fully load before clicking.
Step 2: Refresh the page and try again.
Step 3: Try clicking with a mouse instead of touch, or vice versa.
Step 4: Disable browser extensions (especially ad blockers).
Step 5: Clear browser cache and cookies.
Step 6: Try a different browser.
Step 7: Zoom in or out slightly to ensure you are clicking the correct element.

Alternative solutions:
- Use keyboard navigation (Tab, Enter) if mouse clicks do not work.

Expected result:
- Buttons and links respond to clicks normally.

When human support is required:
- If buttons consistently do not work across multiple browsers.
- If a critical button (e.g., submit, payment) does not work.

Search keywords: buttons not working, click not responding, link not working, button not clickable, form submit not working""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Slow application performance",
        """Issue: Application runs slowly or feels sluggish.

Common symptoms:
- Pages take long to load
- Actions have a noticeable delay
- Animations are choppy
- App feels slow overall

Possible causes:
- Slow internet connection
- Too many apps or browser tabs open
- Device running low on memory
- Outdated app or browser version
- Server-side performance issue
- Accumulated cache data

Step-by-step troubleshooting:
Step 1: Check your internet connection speed.
Step 2: Close unused browser tabs and applications.
Step 3: Restart your device to free up memory.
Step 4: Clear browser or app cache.
Step 5: Update the app or browser to the latest version.
Step 6: Try a different network (e.g., switch from Wi-Fi to mobile data).
Step 7: Check device storage and free up space if nearly full.

Alternative solutions:
- Use the application during off-peak hours if server load is the issue.

Expected result:
- Application responds quickly and operates smoothly.

When human support is required:
- If slowness persists across devices and networks.
- If specific features are consistently slow regardless of connection.

Search keywords: slow application, app running slow, performance slow, application lag, website slow""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Browser compatibility",
        """Issue: Application does not work correctly in your browser.

Common symptoms:
- Features missing or broken in one browser but work in another
- Layout or display issues
- Buttons or forms not working in specific browser
- Application warns about unsupported browser

Possible causes:
- Using an outdated browser version
- Using a browser not supported by the application
- Browser settings blocking required features
- Compatibility mode enabled

Step-by-step troubleshooting:
Step 1: Update your browser to the latest version.
Step 2: Try a supported browser (Chrome, Firefox, Safari, Edge).
Step 3: Disable compatibility mode in your browser settings.
Step 4: Enable JavaScript and cookies in your browser.
Step 5: Clear browser cache and cookies.
Step 6: Try private/incognito browsing mode.

Alternative solutions:
- Switch to a different supported browser.

Expected result:
- Application displays and functions correctly.

When human support is required:
- If the application does not work in any supported browser.

Search keywords: browser compatibility, unsupported browser, browser issue, website not working in browser, browser update""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Network connectivity problems",
        """Issue: Cannot connect to the application due to network issues.

Common symptoms:
- "No internet connection" message
- Application times out when connecting
- Slow or intermittent connection to the service
- Cannot reach the website or app servers

Possible causes:
- Internet service outage
- Weak Wi-Fi signal
- Router or modem issue
- Firewall or security software blocking access
- VPN or proxy interfering
- DNS issue

Step-by-step troubleshooting:
Step 1: Check if other websites and apps work on your device.
Step 2: Restart your router or modem.
Step 3: Move closer to your Wi-Fi router or use a wired connection.
Step 4: Disable VPN or proxy if active.
Step 5: Temporarily disable firewall or security software to test.
Step 6: Restart your device's network settings.
Step 7: Contact your internet service provider if the outage continues.

Alternative solutions:
- Use a mobile hotspot as an alternative connection.

Expected result:
- Stable internet connection and application is reachable.

When human support is required:
- If the issue is specific to this application while all other services work fine.

Search keywords: network connectivity, no internet, connection timeout, cannot connect, network issue, Wi-Fi problem""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),
    (
        "Server connection errors",
        """Issue: Cannot connect to the application servers.

Common symptoms:
- "Server unavailable" or "service unavailable" error
- Connection refused message
- Application cannot reach the backend
- API errors when using the application

Possible causes:
- Server maintenance or outage
- Server overload
- Firewall blocking connection
- DNS resolution failure
- Regional service issue

Step-by-step troubleshooting:
Step 1: Check the service status page for reported outages.
Step 2: Refresh the application after a few minutes.
Step 3: Check your internet connection.
Step 4: Try accessing from a different network.
Step 5: Clear DNS cache on your device.
Step 6: Try again later as server issues are often temporary.

Alternative solutions:
- Use the application at a different time if server load is high.

Expected result:
- Application connects to servers and functions normally.

When human support is required:
- If server connection errors persist for an extended period.
- If the issue affects multiple users (report to support).

Search keywords: server connection error, server unavailable, service unavailable, cannot connect to server, backend error""",
        "Technical Issue", "Troubleshooting", "APPROVED"
    ),

    # ========================================================================
    # F. GENERAL CUSTOMER SUPPORT
    # ========================================================================
    (
        "How to use application features",
        """Issue: Questions about how to use specific features in the application.

Common symptoms:
- Not sure where to find a feature
- Don't know how to complete a task in the app
- Need guidance on using a particular tool
- New user learning the application

Possible causes:
- Unfamiliarity with the application interface
- Feature not clearly labeled
- No tutorial or onboarding completed

Step-by-step troubleshooting:
Step 1: Look for a Help, Guide, or Tour option within the application.
Step 2: Check the application menu or sidebar for the feature you need.
Step 3: Look for tooltips or help icons (?) next to features.
Step 4: Search the help center or documentation for the feature name.
Step 5: Try common icons (plus sign for add, pencil for edit, trash for delete).
Step 6: Contact support if you cannot find how to complete your task.

Alternative solutions:
- Ask the AI assistant for guidance on specific features.

Expected result:
- You understand how to use the application feature.

When human support is required:
- If you need personalized guidance or training on using the application.

Search keywords: how to use, application features, user guide, help, tutorial, feature guide""",
        "General Query", "FAQ", "APPROVED"
    ),
    (
        "General service questions",
        """Issue: General questions about the service, policies, or offerings.

Common symptoms:
- Want to know what services are available
- Questions about pricing or plans
- Questions about service coverage or limitations
- General inquiries about the company

Possible causes:
- Information not easily found on the website
- Need clarification on service details
- New customer exploring options

Step-by-step troubleshooting:
Step 1: Check the website or application for information about services and plans.
Step 2: Review the FAQ or help section.
Step 3: Check your account for plan details and features.
Step 4: Contact support for specific questions not covered in documentation.

Alternative solutions:
- Ask the AI assistant for general information about the service.

Expected result:
- You receive clear information about the service.

When human support is required:
- For detailed questions requiring account-specific or policy-specific answers.

Search keywords: general questions, service information, about the service, company information, service details""",
        "General Query", "FAQ", "APPROVED"
    ),
    (
        "Common customer queries",
        """Issue: Frequently asked questions from customers.

Common symptoms:
- Questions about billing, account, features, or policies
- Need quick answers to common concerns
- Want to understand how something works

Possible causes:
- Common situations that many customers encounter
- Information needed before making decisions

Step-by-step troubleshooting:
Step 1: Review the list of common questions in the help center.
Step 2: Search for keywords related to your question.
Step 3: Check if your question matches any known common queries.
Step 4: Contact support if your question is not answered.

Alternative solutions:
- Ask the AI assistant for answers to common questions.

Expected result:
- You receive answers to common questions.

When human support is required:
- If your question requires account-specific information.

Search keywords: FAQ, common questions, frequently asked, customer questions, general queries""",
        "General Query", "FAQ", "APPROVED"
    ),
    (
        "Frequently encountered problems",
        """Issue: Problems that customers commonly experience and how to resolve them.

Common symptoms:
- Recurring issues across multiple customers
- Well-known problems with established solutions
- Issues that have been reported before

Possible causes:
- Common configuration issues
- Known limitations or bugs
- Frequently misunderstood features

Step-by-step troubleshooting:
Step 1: Search the help center for your specific problem.
Step 2: Check if there is a known issue announcement.
Step 3: Follow the established resolution steps for the problem.
Step 4: Contact support if the problem persists after following known solutions.

Alternative solutions:
- Ask the AI assistant for help with frequently encountered problems.

Expected result:
- You resolve the common problem using established solutions.

When human support is required:
- If the common solution does not resolve your specific instance of the problem.

Search keywords: common problems, frequent issues, known issues, recurring problems, troubleshooting guide""",
        "General Query", "Troubleshooting", "APPROVED"
    ),
]


def seed():
    engine = create_engine(settings.DATABASE_URL)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Roles
    role_objs = {}
    for name in ROLES:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(id=uuid.uuid4(), name=name, description=f"{name} role")
            db.add(r)
            db.commit()
        role_objs[name] = r

    def get_user(email):
        return db.query(User).filter(User.email == email).first()

    def create_user(email, password, full_name, role_name):
        u = get_user(email)
        if not u:
            u = User(
                id=uuid.uuid4(), email=email, password_hash=hash_password(password),
                full_name=full_name, role_id=role_objs[role_name].id, is_active=True, is_verified=True,
            )
            db.add(u)
            db.commit()
        return u

    admin = create_user("admin@example.com", "Admin123!", "System Administrator", "Administrator")
    manager = create_user("manager@example.com", "Manager123!", "Support Manager", "Manager")
    agent = create_user("agent@example.com", "Agent123!", "Support Agent", "Agent")
    customer = create_user("customer@example.com", "Customer123!", "Demo Customer", "Customer")

    # Customer profile
    if not db.query(Customer).filter(Customer.email == "customer@example.com").first():
        db.add(Customer(id=uuid.uuid4(), user_id=customer.id, name="Demo Customer",
                        email="customer@example.com", phone="+1-555-0100", account_status="active"))

    # Agent profile
    if not db.query(Agent).filter(Agent.email == "agent@example.com").first():
        db.add(Agent(id=uuid.uuid4(), user_id=agent.id, employee_id="AGT-001", name="Support Agent",
                     email="agent@example.com", is_available=True))
    db.commit()

    # Statuses
    status_objs = {}
    for name in STATUSES:
        s = db.query(TicketStatus).filter(TicketStatus.name == name).first()
        if not s:
            s = TicketStatus(id=uuid.uuid4(), name=name, description=f"{name} status")
            db.add(s)
            db.commit()
        status_objs[name] = s

    # Priorities
    priority_objs = {}
    for name, level in PRIORITIES:
        p = db.query(TicketPriority).filter(TicketPriority.name == name).first()
        if not p:
            p = TicketPriority(id=uuid.uuid4(), name=name, level=level, description=f"{name} priority")
            db.add(p)
            db.commit()
        priority_objs[name] = p

    # Categories
    category_objs = {}
    for name in CATEGORIES:
        c = db.query(TicketCategory).filter(TicketCategory.name == name).first()
        if not c:
            c = TicketCategory(id=uuid.uuid4(), name=name, description=f"{name} category")
            db.add(c)
            db.commit()
        category_objs[name] = c

    # SLA rules
    for pname, resp, res, esc in SLA_RULES:
        p = priority_objs[pname]
        exists = db.query(SLARule).filter(SLARule.priority_id == p.id).first()
        if not exists:
            db.add(SLARule(id=uuid.uuid4(), priority_id=p.id, response_target_minutes=resp,
                           resolution_target_minutes=res, escalation_threshold_minutes=esc))
    db.commit()

    # Knowledge - insert only if not already present (idempotent)
    for title, content, cat, dtype, status in KNOWLEDGE:
        exists = db.query(KnowledgeDocument).filter(KnowledgeDocument.title == title).first()
        if not exists:
            doc = KnowledgeDocument(
                id=uuid.uuid4(), title=title, content=content, category=cat,
                document_type=dtype, status=status, version="1.0", created_by_id=admin.id,
            )
            db.add(doc)
            db.commit()
            if status == "APPROVED" and content:
                from app.services.rag_service import RAGService
                RAGService(db=db).ingest_document(doc, content)

    db.close()
    print("Seed data created.")
    print(f"Knowledge articles seeded: {len(KNOWLEDGE)} articles")
    print("Credentials: admin@example.com / Admin123! (Administrator)")
    print("             manager@example.com / Manager123! (Manager)")
    print("             agent@example.com / Agent123! (Agent)")
    print("             customer@example.com / Customer123! (Customer)")


if __name__ == "__main__":
    seed()
