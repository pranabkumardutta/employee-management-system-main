"""
Token generation and validation utilities for password reset
Uses Django's built-in PasswordResetTokenGenerator for secure, one-time tokens
"""

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.conf import settings
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
import secrets


class PasswordResetToken:
    """
    Wrapper around Django's PasswordResetTokenGenerator for password reset workflow
    Tokens are tied to user's password and are valid for PASSWORD_RESET_TIMEOUT seconds (24 hours)
    """
    
    @staticmethod
    def generate_token(user):
        """
        Generate a secure password reset token for a user
        
        Args:
            user: User object (accounts.User)
        
        Returns:
            str: URL-safe token string
        """
        token_generator = PasswordResetTokenGenerator()
        token = token_generator.make_token(user)
        return token
    
    @staticmethod
    def validate_token(user, token):
        """
        Validate if a password reset token is still valid for the user
        
        Args:
            user: User object (accounts.User)
            token: Token string to validate
        
        Returns:
            bool: True if token is valid and not expired, False otherwise
        """
        token_generator = PasswordResetTokenGenerator()
        return token_generator.check_token(user, token)
    
    @staticmethod
    def encode_uid(user_id):
        """
        Encode user ID to URL-safe format (for URLs)
        
        Args:
            user_id: User primary key
        
        Returns:
            str: URL-safe encoded user ID
        """
        return urlsafe_base64_encode(force_bytes(str(user_id)))
    
    @staticmethod
    def decode_uid(uidb64):
        """
        Decode URL-safe user ID back to integer
        
        Args:
            uidb64: URL-safe encoded user ID
        
        Returns:
            int or None: User ID if valid, None otherwise
        """
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            return int(uid)
        except (TypeError, ValueError, OverflowError):
            return None


# Initialize token generator
password_reset_token_generator = PasswordResetToken()
