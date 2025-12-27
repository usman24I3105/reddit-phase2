"""
Django REST Framework authentication views.
Converted from FastAPI auth routes.
"""
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.request import Request
import secrets


@api_view(['POST'])
def login(request: Request):
    """
    Simple login endpoint.
    For development: accepts any email/password.
    Returns a mock JWT token.

    Body: {
        "email": "worker@example.com",
        "password": "password123"
    }
    """
    email = request.data.get('email')
    password = request.data.get('password')

    if not email or not password:
        return Response(
            {"error": "Email and password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Generate a simple token (in production, use proper JWT)
    token = f"worker_token_{secrets.token_urlsafe(16)}"

    # Extract worker ID from email
    worker_id = email.split('@')[0] if '@' in email else email

    return Response({
        "token": token,
        "worker_id": worker_id,
        "message": "Login successful"
    })
