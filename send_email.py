"""
שליחת דוח שבועי במייל דרך Gmail SMTP
"""
import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date


def send_report(report_md: str, report_data: dict = None):
    gmail_user = os.environ["GMAIL_USER"]
    gmail_password = os.environ["GMAIL_APP_PASSWORD"]
    email_to = os.environ["EMAIL_TO"]

    today = date.today().strftime("%d/%m/%Y")
    subject = f"דוח ביצועים Meta Ads - Laster - {today}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = email_to
    msg.attach(MIMEText(report_md, "plain", "utf-8"))

    if report_data:
        from email_template import generate_html_email
        html = generate_html_email(report_data)
        msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, email_to, msg.as_string())

    print(f"נשלח ל-{email_to}")
