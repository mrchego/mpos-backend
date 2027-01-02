"""One definition of a valid barcode, tax class and image, shared by create, update and import."""
import re

from django.core.exceptions import ValidationError
from django.db import transaction
from PIL import Image

from lrb.core.exceptions import AppValidationError
from lrb.core.validators.image import validate_image_extension, validate_image_size
from lrb.products.models import TaxClass

_BARCODE = re.compile(r"[A-Za-z0-9-]{4,64}")
MAX_IMAGE_PIXELS = 25_000_000


def clean_barcode(value) -> str:
    barcode = (value or "").strip()
    if barcode and not _BARCODE.fullmatch(barcode):
        raise AppValidationError(
            message="A barcode is 4 to 64 letters, digits or hyphens.", field="barcode"
        )
    return barcode


def clean_tax_class(value) -> str:
    tax_class = (value or "").strip().lower().replace(" ", "_").replace("-", "_")
    if not tax_class:
        return TaxClass.STANDARD
    if tax_class not in TaxClass.values:
        raise AppValidationError(
            message=f"Tax class must be one of: {', '.join(TaxClass.values)}.", field="tax_class"
        )
    return tax_class


def clean_image(image):
    """Check size, extension and that the bytes really are a picture."""
    try:
        validate_image_size(image)
        validate_image_extension(image.name)
    except ValidationError as e:
        raise AppValidationError(message=e.messages[0], field="image")
    try:
        with Image.open(image) as picture:
            if picture.format not in {"JPEG", "PNG", "WEBP"} or picture.width * picture.height > MAX_IMAGE_PIXELS:
                raise ValueError
            picture.verify()
    except Exception:
        raise AppValidationError(message="That file is not a usable picture.", field="image")
    image.seek(0)
    return image


def delete_image_after_commit(image) -> None:
    """Remove the file only once the database change is durable. A rollback keeps the file."""
    if not image:
        return
    storage, name = image.storage, image.name
    transaction.on_commit(lambda: storage.delete(name), robust=True)
