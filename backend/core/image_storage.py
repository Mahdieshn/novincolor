from io import BytesIO
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from PIL import Image, ImageOps


def webp_name(name):
    return str(PurePosixPath(name).with_suffix(".webp"))


def webp_frame(image):
    mode = "RGBA" if image.has_transparency_data else "RGB"
    return ImageOps.exif_transpose(image).convert(mode)


def to_webp(content):
    """Return a WebP file ready to hand to Django's storage backend."""
    content.seek(0)
    with Image.open(content) as image:
        if image.format == "WEBP":
            image.verify()
            content.seek(0)
            return content

        output = BytesIO()
        options = {"quality": 88}
        if image.mode in {"RGB", "RGBA", "P"} and image.info.get("icc_profile"):
            options["icc_profile"] = image.info["icc_profile"]
        if image.format in {"GIF", "PNG", "AVIF"} and getattr(image, "is_animated", False):
            loop = image.info.get("loop", 1)
            frames, durations = [], []
            first_frame = int(bool(image.info.get("default_image")))
            for index in range(first_frame, image.n_frames):
                image.seek(index)
                frames.append(webp_frame(image))
                durations.append(round(image.info.get("duration") or 100))
            frames[0].save(
                output, "WEBP", save_all=True, append_images=frames[1:],
                duration=durations, loop=loop, background=(0, 0, 0, 0), **options,
            )
        else:
            webp_frame(image).save(output, "WEBP", **options)
    return ContentFile(output.getvalue())


class WebPImageStorage(FileSystemStorage):
    def save(self, name, content, max_length=None):
        return super().save(webp_name(name or content.name), to_webp(content), max_length=max_length)


image_storage = WebPImageStorage()
