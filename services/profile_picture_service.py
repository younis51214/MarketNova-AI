# MARKETNOVA AI
# SECURE PROFILE PICTURE SERVICE

import io
import warnings

from PIL import Image, ImageOps


MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_IMAGE_PIXELS = 16000000

ALLOWED_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP"
}


class ProfilePictureError(Exception):
    pass


def process_profile_picture(upload):

    if upload is None or not upload.filename:

        raise ProfilePictureError(
            "Please select a profile picture."
        )

    raw = upload.stream.read(MAX_FILE_SIZE + 1)

    if not raw:

        raise ProfilePictureError(
            "The selected image is empty."
        )

    if len(raw) > MAX_FILE_SIZE:

        raise ProfilePictureError(
            "Maximum image size is 2 MB."
        )

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(io.BytesIO(raw)) as image:

                if image.format not in ALLOWED_FORMATS:

                    raise ProfilePictureError(
                        "Only JPG, PNG and WebP are allowed."
                    )

                if image.width * image.height > MAX_IMAGE_PIXELS:

                    raise ProfilePictureError(
                        "Image resolution is too large."
                    )

                if getattr(image, "is_animated", False):

                    raise ProfilePictureError(
                        "Animated images are not allowed."
                    )

                image.verify()

            with Image.open(io.BytesIO(raw)) as image:

                image = ImageOps.exif_transpose(image)

                image = image.convert("RGB")

                image = ImageOps.fit(
                    image,
                    (512, 512),
                    method=Image.Resampling.LANCZOS
                )

                clean_image = Image.new(
                    "RGB",
                    (512, 512)
                )

                clean_image.paste(image)

                output = io.BytesIO()

                clean_image.save(
                    output,
                    format="JPEG",
                    quality=90,
                    optimize=True
                )

                return output.getvalue()

    except ProfilePictureError:

        raise

    except Exception as error:

        raise ProfilePictureError(
            "Invalid or unsupported image file."
        ) from error