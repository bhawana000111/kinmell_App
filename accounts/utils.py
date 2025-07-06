import os
from django.core.exceptions import ValidationError
from django.conf import settings


def validate_file_extension(value):
    """
    Validate uploaded file extension
    """
    ext = os.path.splitext(value.name)[1].lower().lstrip('.')
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise ValidationError(
            f'Unsupported file extension. Allowed extensions: {", ".join(settings.ALLOWED_EXTENSIONS)}'
        )


def validate_file_size(value):
    """
    Validate uploaded file size
    """
    if value.size > settings.MAX_UPLOAD_SIZE:
        size_mb = settings.MAX_UPLOAD_SIZE / (1024 * 1024)
        raise ValidationError(f'File too large. Maximum size allowed is {size_mb}MB')


def validate_company_document(value):
    """
    Combined validation for company documents
    """
    validate_file_extension(value)
    validate_file_size(value)


def generate_secure_password(length=12):
    """
    Generate a secure random password
    """
    import secrets
    import string
    
    # Define character sets
    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    digits = string.digits
    special = "!@#$%^&*"
    
    # Ensure at least one character from each set
    password = [
        secrets.choice(lowercase),
        secrets.choice(uppercase),
        secrets.choice(digits),
        secrets.choice(special)
    ]
    
    # Fill the rest with random characters
    all_chars = lowercase + uppercase + digits + special
    for _ in range(length - 4):
        password.append(secrets.choice(all_chars))
    
    # Shuffle the password list
    secrets.SystemRandom().shuffle(password)
    
    return ''.join(password)


def get_file_type(filename):
    """
    Get file type based on extension
    """
    ext = os.path.splitext(filename)[1].lower()
    
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
    document_extensions = ['.pdf', '.doc', '.docx', '.txt']
    
    if ext in image_extensions:
        return 'image'
    elif ext in document_extensions:
        return 'document'
    else:
        return 'unknown'


def format_file_size(size_bytes):
    """
    Format file size in human readable format
    """
    if size_bytes == 0:
        return "0B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f}{size_names[i]}"
