from app.core.config import get_settings
from app.services.storage import ensure_storage, resolve_storage_path


SUPPORTED_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}


def prepare_document_for_ocr(storage_path: str, document_id: int) -> dict:
    source_path = resolve_storage_path(storage_path)
    settings = get_settings()
    result = {
        "ocr_input_path": str(source_path),
        "preview_image_path": None,
        "width": None,
        "height": None,
        "metadata": {
            "status": "skipped",
            "reason": "unsupported_file_type",
            "source_path": str(source_path),
        },
    }

    if not settings.enable_image_preprocessing:
        result["metadata"] = {
            "status": "skipped",
            "reason": "disabled",
            "source_path": str(source_path),
        }
        return result

    if source_path.suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
        return result

    try:
        from PIL import Image, ImageFilter, ImageOps, UnidentifiedImageError
    except ImportError:
        result["metadata"] = {
            "status": "skipped",
            "reason": "pillow_not_installed",
            "source_path": str(source_path),
        }
        return result

    processed_root = ensure_storage() / "processed"
    processed_root.mkdir(parents=True, exist_ok=True)
    target_path = processed_root / f"document_{document_id}_prepared.png"

    try:
        with Image.open(source_path) as raw_image:
            prepared = ImageOps.exif_transpose(raw_image)
            original_width, original_height = prepared.size
            prepared = prepared.convert("L")
            prepared = ImageOps.autocontrast(prepared)
            prepared = prepared.filter(ImageFilter.MedianFilter(size=3))
            prepared = prepared.filter(ImageFilter.SHARPEN)
            max_dimension = max(1, settings.preprocessing_max_dimension)
            prepared.thumbnail((max_dimension, max_dimension))
            prepared.save(target_path, format="PNG", optimize=True)
            result["ocr_input_path"] = str(target_path)
            result["preview_image_path"] = str(target_path)
            result["width"] = prepared.width
            result["height"] = prepared.height
            result["metadata"] = {
                "status": "prepared",
                "source_path": str(source_path),
                "output_path": str(target_path),
                "transforms": [
                    "exif_transpose",
                    "grayscale",
                    "autocontrast",
                    "median_filter",
                    "sharpen",
                    "thumbnail",
                ],
                "original_size": [original_width, original_height],
                "processed_size": [prepared.width, prepared.height],
            }
            return result
    except (UnidentifiedImageError, OSError, ValueError):
        result["metadata"] = {
            "status": "skipped",
            "reason": "invalid_image_payload",
            "source_path": str(source_path),
        }
        return result
