
import secrets
import string
import random
import time
import hmac
import hashlib

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from flask import session, current_app


# ==========================================
# MARKETNOVA AI - CAPTCHA SECURITY SERVICE
# ==========================================

CAPTCHA_LENGTH = 6
CAPTCHA_EXPIRY = 180

WIDTH = 300
HEIGHT = 85

secure_random = secrets.SystemRandom()


# ==========================================
# GENERATE RANDOM CAPTCHA
# ==========================================

def generate_captcha():

    uppercase = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    lowercase = "abcdefghjkmnpqrstuvwxyz"
    numbers = "23456789"

    characters = uppercase + lowercase + numbers

    code = [
        secrets.choice(uppercase),
        secrets.choice(lowercase),
        secrets.choice(numbers)
    ]

    for _ in range(CAPTCHA_LENGTH - 3):
        code.append(secrets.choice(characters))

    secure_random.shuffle(code)

    return "".join(code)


# ==========================================
# SECURE CAPTCHA HASH
# ==========================================

def hash_captcha(code, salt):

    secret_key = current_app.config["SECRET_KEY"]

    return hmac.new(
        str(secret_key).encode("utf-8"),
        f"{salt}:{code}".encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


# ==========================================
# LOAD CAPTCHA FONT
# ==========================================

def load_font(size=40):

    fonts = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "DejaVuSans-Bold.ttf"
    ]

    for font in fonts:

        try:
            return ImageFont.truetype(font, size)

        except OSError:
            continue

    return ImageFont.load_default(size=size)


# ==========================================
# CREATE PROFESSIONAL CAPTCHA IMAGE
# ==========================================

def create_captcha_image(code):

    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        "#eaf1f8"
    )

    draw = ImageDraw.Draw(image)

    rng = secrets.SystemRandom()

    # Restrained background noise.
    for _ in range(32):
        x = rng.randrange(WIDTH)
        y = rng.randrange(HEIGHT)

        draw.point(
            (x, y),
            fill="#b9c9da"
        )

    draw.line(
        [
            (0, 31),
            (70, 22),
            (150, 39),
            (225, 27),
            (WIDTH, 35)
        ],
        fill="#b8c9dd",
        width=1
    )

    font = load_font(37)

    margin = 28

    step = (
        WIDTH - margin * 2
    ) / max(1, len(code) - 1)

    colors = [
        "#172b48",
        "#243b58",
        "#304968"
    ]

    for index, char in enumerate(code):

        glyph = Image.new(
            "RGBA",
            (64, 68),
            (0, 0, 0, 0)
        )

        painter = ImageDraw.Draw(glyph)

        box = painter.textbbox(
            (0, 0),
            char,
            font=font
        )

        width = box[2] - box[0]
        height = box[3] - box[1]

        painter.text(
            (
                (64 - width) / 2 - box[0],
                (68 - height) / 2 - box[1]
            ),
            char,
            font=font,
            fill=rng.choice(colors)
        )

        glyph = glyph.rotate(
            rng.randint(-9, 9),
            resample=Image.Resampling.BICUBIC,
            expand=True
        )

        x = margin + index * step
        y = HEIGHT / 2 + rng.randint(-3, 3)

        image.paste(
            glyph,
            (
                round(x - glyph.width / 2),
                round(y - glyph.height / 2)
            ),
            glyph
        )

    # A thin interference line, without heavy clutter.
    draw.line(
        [
            (0, 60),
            (80, 46),
            (170, 54),
            (245, 45),
            (WIDTH, 51)
        ],
        fill="#a9bbcf",
        width=1
    )

    return image


# ==========================================
# CREATE CAPTCHA SESSION
# ==========================================

def create_captcha():

    code = generate_captcha()

    salt = secrets.token_hex(16)

    session["captcha_hash"] = hash_captcha(
        code,
        salt
    )

    session["captcha_salt"] = salt

    session["captcha_created"] = time.time()

    image = create_captcha_image(code)

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    buffer.seek(0)

    return buffer


# ==========================================
# VALIDATE CAPTCHA
# ==========================================

def verify_captcha(user_input):

    expected_hash = session.pop(
        "captcha_hash",
        None
    )

    salt = session.pop(
        "captcha_salt",
        None
    )

    created = session.pop(
        "captcha_created",
        None
    )

    if not expected_hash or not salt or not created:

        return False, (
            "CAPTCHA is missing. "
            "Please refresh the CAPTCHA."
        )

    if time.time() - created > CAPTCHA_EXPIRY:

        return False, (
            "CAPTCHA has expired. "
            "Please generate a new CAPTCHA."
        )

    user_input = str(user_input or "").strip()

    if len(user_input) != CAPTCHA_LENGTH:

        return False, "Incorrect CAPTCHA."

    submitted_hash = hash_captcha(
        user_input,
        salt
    )

    if not hmac.compare_digest(
        submitted_hash,
        expected_hash
    ):

        return False, (
            "Incorrect CAPTCHA. "
            "Please try again."
        )

    return True, (
        "CAPTCHA verified successfully."
    )


# ==========================================
# END OF CAPTCHA SECURITY SERVICE
# ==========================================
