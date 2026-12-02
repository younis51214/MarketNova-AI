
import re
import math


class ProductDesignEngine:

    VERSION = "1.0.0"

    CATEGORIES = {
        "perfume": {
            "shape": "perfume_bottle",
            "width": 1.5,
            "height": 2.6,
            "depth": 0.9,
            "material": "glass"
        },
        "beverage": {
            "shape": "beverage_can",
            "width": 1.4,
            "height": 2.8,
            "depth": 1.4,
            "material": "metal"
        },
        "cosmetics": {
            "shape": "cosmetic_jar",
            "width": 2.0,
            "height": 1.3,
            "depth": 2.0,
            "material": "plastic"
        },
        "packaging": {
            "shape": "product_box",
            "width": 1.8,
            "height": 2.6,
            "depth": 1.2,
            "material": "cardboard"
        },
        "bottle": {
            "shape": "product_bottle",
            "width": 1.4,
            "height": 3.0,
            "depth": 1.4,
            "material": "plastic"
        },
        "container": {
            "shape": "product_container",
            "width": 1.8,
            "height": 2.0,
            "depth": 1.8,
            "material": "plastic"
        }
    }

    MATERIALS = {
        "glass": {
            "metalness": 0.0,
            "roughness": 0.12,
            "transmission": 0.75,
            "opacity": 1.0
        },
        "metal": {
            "metalness": 0.9,
            "roughness": 0.25,
            "transmission": 0.0,
            "opacity": 1.0
        },
        "plastic": {
            "metalness": 0.05,
            "roughness": 0.35,
            "transmission": 0.0,
            "opacity": 1.0
        },
        "wood": {
            "metalness": 0.0,
            "roughness": 0.85,
            "transmission": 0.0,
            "opacity": 1.0
        },
        "cardboard": {
            "metalness": 0.0,
            "roughness": 0.95,
            "transmission": 0.0,
            "opacity": 1.0
        }
    }

    STYLES = (
        "luxury",
        "minimal",
        "modern",
        "classic",
        "futuristic",
        "eco"
    )

    VIEWS = (
        "front",
        "back",
        "left",
        "right",
        "top",
        "bottom",
        "perspective"
    )

    ALLOWED_FIELDS = {
        "business",
        "product",
        "category",
        "description",
        "audience",
        "primary_color",
        "secondary_color",
        "material",
        "style",
        "width",
        "height",
        "depth"
    }

    @staticmethod
    def validate_text(value, name, maximum):

        if not isinstance(value, str):
            raise ValueError(f"{name} must be text.")

        value = value.strip()

        if not value:
            raise ValueError(f"{name} is required.")

        if len(value) > maximum:
            raise ValueError(f"{name} is too long.")

        if any(ord(char) < 32 for char in value):
            raise ValueError(
                f"{name} contains invalid characters."
            )

        return value

    @staticmethod
    def validate_color(value):

        if not isinstance(value, str):
            raise ValueError("Invalid product color.")

        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError(
                "Color must use hexadecimal format."
            )

        return value.upper()

    @staticmethod
    def validate_dimension(value):

        if type(value) not in (int, float):
            raise ValueError("Invalid product dimension.")

        if not 0.25 <= value <= 10:
            raise ValueError(
                "Dimensions must be between 0.25 and 10."
            )

        if not math.isfinite(value):
            raise ValueError("Invalid product dimension.")

        return round(float(value), 3)

    @classmethod
    def analyze(cls, payload):

        if not isinstance(payload, dict):
            raise ValueError("Invalid design request.")

        if set(payload) - cls.ALLOWED_FIELDS:
            raise ValueError("Unsupported design fields.")

        business = cls.validate_text(
            payload.get("business"),
            "Business name",
            80
        )

        product = cls.validate_text(
            payload.get("product"),
            "Product name",
            80
        )

        description = cls.validate_text(
            payload.get("description"),
            "Product description",
            1000
        )

        audience = cls.validate_text(
            payload.get("audience"),
            "Target audience",
            200
        )

        category = payload.get("category")

        if (
            not isinstance(category, str)
            or category not in cls.CATEGORIES
        ):
            raise ValueError(
                "Unsupported product category."
            )

        category_data = cls.CATEGORIES[category]

        style = payload.get("style", "luxury")

        if style not in cls.STYLES:
            raise ValueError("Unsupported design style.")

        material = payload.get(
            "material",
            category_data["material"]
        )

        if (
            not isinstance(material, str)
            or material not in cls.MATERIALS
        ):
            raise ValueError("Unsupported material.")

        primary = cls.validate_color(
            payload.get("primary_color", "#101820")
        )

        secondary = cls.validate_color(
            payload.get("secondary_color", "#D4AF37")
        )

        dimensions = {
            key: cls.validate_dimension(
                payload.get(key, category_data[key])
            )
            for key in ("width", "height", "depth")
        }

        # Cylindrical models use equal width and depth.

        if category in (
            "beverage",
            "cosmetics",
            "bottle",
            "container"
        ):
            if dimensions["width"] != dimensions["depth"]:
                raise ValueError(
                    "Cylindrical products require equal "
                    "width and depth."
                )

        return {
            "success": True,
            "engine_version": cls.VERSION,
            "generation_method": "procedural",
            "product": {
                "business": business,
                "name": product,
                "category": category,
                "description": description,
                "audience": audience
            },
            "design": {
                "shape": category_data["shape"],
                "style": style,
                "primary_color": primary,
                "secondary_color": secondary,
                "material": material,
                "material_properties": dict(
                    cls.MATERIALS[material]
                ),
                "dimensions": dimensions
            },
            "viewer": {
                "supports_2d": True,
                "supports_3d": True,
                "views": list(cls.VIEWS)
            },
            "limitations": [
                "Concept visualization, not manufacturing CAD.",
                "Dimensions are relative scene units.",
                "Geometry is based on supported product shapes.",
                "AI image generation requires a separate provider."
            ]
        }
