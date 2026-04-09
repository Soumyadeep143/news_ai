# SendGrid / SMTP — broadcast favorites

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List
import os
import logging


class EmailService:
    """Email broadcasting service"""
    
    def __init__(self, smtp_server: str = None, smtp_port: int = 587):
        self.logger = logging.getLogger(__name__)
        self.smtp_server = smtp_server or os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = smtp_port
        self.sender_email = os.getenv("SENDER_EMAIL")
        self.sender_password = os.getenv("SENDER_PASSWORD")
    
    def send_news_digest(self, recipient: str, articles: List[dict]) -> bool:
        """Send news digest email"""
        try:
            # Create email message
            message = MIMEMultipart("alternative")
            message["Subject"] = "Your AI News Digest"
            message["From"] = self.sender_email
            message["To"] = recipient
            
            # Create email body
            html = self._create_html_digest(articles)
            message.attach(MIMEText(html, "html"))
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.sendmail(self.sender_email, recipient, message.as_string())
            
            self.logger.info(f"Email sent to {recipient}")
            return True
        
        except Exception as e:
            self.logger.error(f"Error sending email: {e}")
            return False
    
    def _create_html_digest(self, articles: List[dict]) -> str:
        """Create HTML email digest"""
        html = "<html><body><h1>AI News Digest</h1><ul>"
        
        for article in articles:
            html += f"""
            <li>
                <h3>{article['title']}</h3>
                <p>{article['summary'][:200]}...</p>
                <p><a href="{article['url']}">Read more</a></p>
            </li>
            """
        
        html += "</ul></body></html>"
        return html
