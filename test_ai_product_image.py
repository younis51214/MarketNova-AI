
from pathlib import Path
from dotenv import dotenv_values
from google import genai
from google.genai import types

from PIL import Image
from io import BytesIO


config = dotenv_values(".env")

api_key = config.get("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("Gemini API key is missing.")

client = genai.Client(api_key=api_key)

prompt = """
Create a photorealistic commercial product image
of premium wireless over-ear headphones.

Product name: NovaSound Pro
Brand: MarketNova AI
Primary color: Matte black
Accent color: Metallic gold
Material: Premium aluminum and soft leather

Requirements:
- Professional studio lighting
- Realistic product geometry
- Premium commercial photography
- Three-quarter perspective
- Clean dark background
- High-quality material textures
- Centered product composition
"""

print("Generating AI product image...")

try:

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite-image",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"]
        )
    )

    output = Path("instance/product_studio")
    output.mkdir(parents=True, exist_ok=True)

    generated = False

    for index, part in enumerate(response.parts or []):

        if part.inline_data and part.inline_data.data:

            image = Image.open(
                BytesIO(part.inline_data.data)
            )

            filename = output / f"ai_product_test_{index}.png"

            image.save(filename, format="PNG")

            print("AI image generated successfully.")
            print("Saved:", filename.resolve())

            generated = True

        elif part.text:

            print(part.text)

    if not generated:

        print("No image returned by the AI model.")

except Exception as error:

    print("AI image generation failed.")
    print(type(error).__name__)
    print(str(error))


