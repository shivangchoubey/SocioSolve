import os
import uuid
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from PIL import Image

ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_DOCUMENT_EXTENSIONS = ['.pdf', '.docx', '.doc', '.txt', '.csv', '.xlsx', '.png', '.jpg', '.jpeg']
DANGEROUS_EXTENSIONS = [
    '.exe', '.bat', '.cmd', '.sh', '.py', '.js', '.vbs', '.scr', '.msi', 
    '.php', '.phtml', '.html', '.htm', '.jsp', '.asp', '.aspx', '.jar', '.com'
]
MAX_DOCUMENT_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def generate_safe_filename(original_name, prefix='file'):
    """
    Generates a sanitized, collision-resistant, path-traversal-proof filename.
    Strips directory separators, special characters, and appends a secure hex identifier.
    """
    if not original_name:
        return f"{prefix}_{uuid.uuid4().hex[:8]}.dat"
    base, ext = os.path.splitext(os.path.basename(original_name))
    safe_base = slugify(base)[:35] or prefix
    unique_id = uuid.uuid4().hex[:8]
    return f"{safe_base}_{unique_id}{ext.lower()}"


def validate_image_file(file):
    """
    Validates uploaded image file extension, size, and integrity.
    Prevents execution of malicious payloads masquerading as images.
    """
    if not file:
        return

    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported image format '{ext}'. Allowed image formats are: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}."
        )

    if file.size > MAX_IMAGE_SIZE_BYTES:
        max_mb = MAX_IMAGE_SIZE_BYTES // (1024 * 1024)
        raise ValidationError(f"Image file exceeds maximum allowable size of {max_mb} MB.")

    # Integrity verification using Pillow
    try:
        file.seek(0)
        img = Image.open(file)
        img.verify()
        file.seek(0)
    except Exception:
        raise ValidationError("Corrupt or invalid image file. Please upload a genuine photo.")


def validate_document_file(file):
    """
    Validates uploaded documents.
    Explicitly rejects executables, scripts, and oversized attachments.
    """
    if not file:
        return

    ext = os.path.splitext(file.name)[1].lower()

    if ext in DANGEROUS_EXTENSIONS:
        raise ValidationError(f"Security Alert: Executable or script file extension '{ext}' is forbidden.")

    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            f"Unsupported document format '{ext}'. Allowed formats are: {', '.join(ALLOWED_DOCUMENT_EXTENSIONS)}."
        )

    if file.size > MAX_DOCUMENT_SIZE_BYTES:
        max_mb = MAX_DOCUMENT_SIZE_BYTES // (1024 * 1024)
        raise ValidationError(f"Document file exceeds maximum allowable size of {max_mb} MB.")
