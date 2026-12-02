
import json

from pathlib import Path

from services.universal_product_engine import (
    UniversalProductEngine
)

from services.ai_geometry_validator import (
    AIGeometryValidator
)


print("=" * 55)
print("MARKETNOVA UNIVERSAL AI PRODUCT ENGINE")
print("=" * 55)

payload = {
    "business": "NovaSound",
    "product": "Premium Wireless Headphones",
    "description": (
        "Over-ear wireless headphones with a curved "
        "headband, two padded ear cups, adjustable "
        "supports and metallic gold accents."
    ),
    "audience": "Premium music listeners",
    "primary_color": "#101820",
    "secondary_color": "#D4AF37",
    "style": "luxury"
}

try:

    print("Connecting to Gemini AI...")

    result = UniversalProductEngine.analyze(payload)

    assert result["success"] is True

    assert result["component_count"] > 0

    AIGeometryValidator.validate(result["design"])

    print("\nAI DESIGN GENERATED SUCCESSFULLY")

    print(
        "Detected category:",
        result["design"]["category"]
    )

    print(
        "Generated components:",
        result["component_count"]
    )

    print(
        "Generation method:",
        result["generation_method"]
    )

    print("\nProduct components:")

    for index, component in enumerate(
        result["design"]["components"],
        start=1
    ):

        print(
            f"{index}. "
            f"{component['name']} - "
            f"{component['shape']}"
        )

    output = Path("instance/product_studio")

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = output / "universal_ai_test.json"

    filename.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print("\nSaved:", filename)

    print("\nUNIVERSAL AI ENGINE TEST PASSED")

except Exception as error:

    print("\nUNIVERSAL AI ENGINE TEST FAILED")

    print("Error type:", type(error).__name__)

    print(
        "Status:",
        getattr(error, "code", "Local validation error")
    )

    raise SystemExit(1)
