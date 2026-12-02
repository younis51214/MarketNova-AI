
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
        "#1e293b"
    )

    draw = ImageDraw.Draw(image)

    colors = [
        "#67e8f9",
        "#c4b5fd",
        "#f8fafc",
        "#22d3ee",
        "#a5b4fc"
    ]

    # Background noise

    for _ in range(350):

        x = secure_random.randint(0, WIDTH - 1)
        y = secure_random.randint(0, HEIGHT - 1)

        draw.point(
            (x, y),
            fill=secure_random.choice([
                "#334155",
                "#475569",
                "#64748b"
            ])
        )

    font = load_font(40)

    # Generate distorted characters

    for index, character in enumerate(code):

        character_image = Image.new(
            "RGBA",
            (58, 65),
            (0, 0, 0, 0)
        )

        character_draw = ImageDraw.Draw(
            character_image
        )

        character_draw.text(
            (29, 32),
            character,
            font=font,
            fill=secure_random.choice(colors),
            anchor="mm"
        )

        character_image = character_image.rotate(
            secure_random.randint(-18, 18),
            resample=Image.Resampling.BICUBIC,
            expand=True
        )

        x = 10 + index * 44

        y = secure_random.randint(4, 10)

        image.paste(
            character_image,
            (x, y),
            character_image
        )

    # Security interference lines

    draw = ImageDraw.Draw(image)

    for _ in range(4):

        points = [
            (0, secure_random.randint(10, 75)),
            (75, secure_random.randint(10, 75)),
            (150, secure_random.randint(10, 75)),
            (225, secure_random.randint(10, 75)),
            (300, secure_random.randint(10, 75))
        ]

        draw.line(
            points,
            fill="#64748b",
            width=1
        )

    # Rounded border

    draw.rounded_rectangle(
        (0, 0, WIDTH - 1, HEIGHT - 1),
        radius=8,
        outline="#475569",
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
