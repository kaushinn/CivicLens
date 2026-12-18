import io
import math
from flask import abort
from PIL import Image,ImageOps,ImageStat,UnidentifiedImageError

Image.MAX_IMAGE_PIXELS=24_000_000

def coords(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        abort(400, "Enter both location coordinates.")
    if not (math.isfinite(lat) and -90 <= lat <= 90 and math.isfinite(lon) and -180 <= lon <= 180):
        abort(400, "Check the location coordinates.")
    return lat, lon


def photograph(upload):
    try:
        with Image.open(upload) as img:
            if img.format not in ("JPEG", "PNG", "WEBP") or img.width*img.height > Image.MAX_IMAGE_PIXELS:
                abort(400, "Choose a JPG, PNG or WebP image under 24 megapixels.")
            img = ImageOps.exif_transpose(img)
            img.thumbnail((1400, 1400))
            output = io.BytesIO()
            img.convert("RGB").save(output, "JPEG", quality=84)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        abort(400, "The photo could not be read.")



def low_detail(photo):
    try:
        with Image.open(io.BytesIO(bytes(photo))) as image:
            image.thumbnail((96,96))
            return max(ImageStat.Stat(image.convert("RGB")).stddev)<2
    except (OSError, ValueError):
        return False
