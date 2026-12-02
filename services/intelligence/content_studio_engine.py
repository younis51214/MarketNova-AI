class ContentStudioEngine:

    TYPES = (
        "Social Media",
        "Advertisement",
        "Email Marketing",
        "Product Description"
    )

    TONES = (
        "Professional",
        "Friendly",
        "Persuasive"
    )

    @staticmethod
    def text(data, key, maximum):

        value = data.get(key)

        if not isinstance(value, str):
            raise ValueError(f"Invalid {key}.")

        value = value.strip()

        if not value or len(value) > maximum:
            raise ValueError(f"Invalid {key} length.")

        return value

    @classmethod
    def analyze(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid content request.")

        expected = {
            "business",
            "product",
            "audience",
            "benefit",
            "content_type",
            "tone"
        }

        if set(data) != expected:
            raise ValueError("Missing or unexpected fields.")

        business = cls.text(data, "business", 100)

        product = cls.text(data, "product", 150)

        audience = cls.text(data, "audience", 150)

        benefit = cls.text(data, "benefit", 300)

        content_type = cls.text(data, "content_type", 50)

        tone = cls.text(data, "tone", 30)

        if content_type not in cls.TYPES:
            raise ValueError("Unsupported content type.")

        if tone not in cls.TONES:
            raise ValueError("Unsupported tone.")

        openings = {
            "Professional": f"Introducing {product} from {business}.",
            "Friendly": f"Meet {product} from {business}!",
            "Persuasive": f"Discover what {product} can offer you."
        }

        opening = openings[tone]

        headlines = [
            f"Discover {product}",
            f"{product} by {business}",
            f"Explore {product} for {audience}"
        ]

        if content_type == "Social Media":

            content = (
                f"{opening}\n\n"
                f"Designed for {audience}.\n"
                f"Key benefit: {benefit}.\n\n"
                f"Explore more with {business}."
            )

        elif content_type == "Advertisement":

            content = (
                f"{headlines[0]}\n\n"
                f"For {audience} looking for "
                f"{benefit}.\n\n"
                f"Learn more about {product} today."
            )

        elif content_type == "Email Marketing":

            content = (
                f"Subject: Discover {product}\n\n"
                f"Hello,\n\n"
                f"{opening}\n\n"
                f"We would like to introduce our offering "
                f"for {audience}.\n\n"
                f"Key benefit: {benefit}.\n\n"
                f"Contact us to learn more.\n\n"
                f"Best regards,\n"
                f"{business}"
            )

        else:

            content = (
                f"{product}\n\n"
                f"Presented by {business}.\n\n"
                f"Target audience: {audience}.\n\n"
                f"Key benefit: {benefit}.\n\n"
                f"Contact {business} for further details."
            )

        return {
            "success": True,
            "metrics": {
                "Word Count": len(content.split()),
                "Headline Variations": len(headlines),
                "Content Type": content_type,
                "Tone": tone
            },
            "content": content,
            "recommendations": headlines,
            "limitations": [
                "Content is generated using structured templates.",
                "Product benefits are supplied by the user.",
                "Review all claims before publishing.",
                "No external generative AI service is connected."
            ]
        }