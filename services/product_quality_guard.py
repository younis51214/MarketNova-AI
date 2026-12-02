import math
import re


class ProductQualityGuard:

    VERSION = "1.0.0"

    @classmethod
    def validate(cls, product, design):

        components = design["components"]

        if not components:
            raise ValueError("Product geometry is empty.")

        names = set()
        signatures = set()

        for component in components:

            name = component["name"].casefold()

            if name in names:
                raise ValueError("Duplicate component name.")

            names.add(name)

            signature = (
                component["shape"],
                tuple(component["position"]),
                tuple(component["rotation"]),
                tuple(component["size"]),
                component["color"],
                component["material"],
                repr(component.get("parameters", {}))
            )

            if signature in signatures:
                raise ValueError("Duplicate geometry detected.")

            signatures.add(signature)

        product_name = product["product"].casefold()

        if re.search(r"\b(headphones?|headsets?)\b", product_name):

            cls.validate_headphones(components)

        return design

    @staticmethod
    def validate_headphones(components):

        headbands = [
            c for c in components
            if "headband" in c["name"].casefold()
        ]

        if not headbands:
            raise ValueError("Headphone headband is missing.")

        for band in headbands:

            if band["shape"] in {"torus", "ring"}:
                raise ValueError(
                    "Headphone headband cannot be a closed ring."
                )

        open_bands = [
            c for c in headbands
            if c["shape"] in {"partial_arc", "curved_tube"}
        ]

        if not open_bands:
            raise ValueError("Open headphone headband required.")

        cups = [
            c for c in components
            if any(
                word in c["name"].casefold()
                for word in (
                    "ear cup",
                    "earcup",
                    "ear cushion",
                    "ear pad",
                    "earpad"
                )
            )
        ]

        if len(cups) < 2:
            raise ValueError("Two headphone earcups required.")

        band = max(open_bands, key=lambda c: c["size"][0])

        center_x = band["position"][0]

        left = [
            c for c in cups
            if c["position"][0] < center_x
        ]

        right = [
            c for c in cups
            if c["position"][0] > center_x
        ]

        if not left or not right:
            raise ValueError(
                "Headphone earcups must occupy opposite sides."
            )

        if not any(
            c["position"][1] < band["position"][1]
            for c in left
        ):
            raise ValueError("Left earcup position is invalid.")

        if not any(
            c["position"][1] < band["position"][1]
            for c in right
        ):
            raise ValueError("Right earcup position is invalid.")

        return True
