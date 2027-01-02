import os
import uuid


def product_image_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    # Random name: never trust the client's filename, and a new URL busts browser caches.
    return os.path.join("companies", str(instance.company_id), "products", f"{uuid.uuid4().hex}{ext}")
