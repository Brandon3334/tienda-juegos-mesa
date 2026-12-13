import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.http import require_safe


_PUBLIC_IMAGE_TYPES = {
    "image/bmp",
    "image/gif",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "image/webp",
}


@require_safe
def serve_public_media(request, path):
    media_root = Path(settings.MEDIA_ROOT).resolve()
    try:
        media_file = (media_root / path).resolve(strict=True)
        media_file.relative_to(media_root)
    except (OSError, ValueError):
        raise Http404

    content_type = mimetypes.guess_type(media_file.name)[0]
    if not media_file.is_file() or content_type not in _PUBLIC_IMAGE_TYPES:
        raise Http404

    try:
        image = media_file.open("rb")
    except FileNotFoundError:
        raise Http404

    return FileResponse(image, content_type=content_type)
