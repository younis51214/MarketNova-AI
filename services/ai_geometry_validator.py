
import math
import re


class AIGeometryValidator:

    MAX_COMPONENTS = 100
    MAX_POINTS = 24

    SHAPES = {
        "box",
        "rounded_box",
        "sphere",
        "cylinder",
        "cone",
        "torus",
        "capsule",
        "ring",
        "partial_arc",
        "curved_tube",
        "tapered_cylinder",
        "ellipsoid",
        "rounded_panel",
        "lathe"
    }

    MATERIALS = {
        "plastic",
        "metal",
        "glass",
        "rubber",
        "wood",
        "fabric",
        "ceramic",
        "leather"
    }

    @staticmethod
    def number(value, minimum, maximum):

        if type(value) not in (int, float):
            raise ValueError("Invalid numeric value.")

        if not minimum <= value <= maximum:
            raise ValueError("Numeric value out of range.")

        if not math.isfinite(value):
            raise ValueError("Non-finite numeric value.")

        return round(float(value), 4)

    @classmethod
    def vector(cls, value, minimum, maximum):

        if not isinstance(value, list) or len(value) != 3:
            raise ValueError("Invalid geometry vector.")

        return [
            cls.number(item, minimum, maximum)
            for item in value
        ]

    @staticmethod
    def text(value, maximum):

        if not isinstance(value, str):
            raise ValueError("Invalid text value.")

        if len(value) > maximum * 2:
            raise ValueError("Text exceeds maximum size.")

        if any(
            ord(char) < 32 and char not in "\n\r\t"
            for char in value
        ):
            raise ValueError("Invalid text characters.")

        value = " ".join(value.split())

        if not value or len(value) > maximum:
            raise ValueError("Invalid text length.")

        return value

    @staticmethod
    def color(value):

        if not isinstance(value, str):
            raise ValueError("Invalid color.")

        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Invalid hexadecimal color.")

        return value.upper()

    @classmethod
    def validate_parameters(cls, shape, parameters):

        if not isinstance(parameters, dict):
            raise ValueError("Invalid shape parameters.")

        if shape == "partial_arc":

            allowed = {
                "start_angle",
                "arc_angle",
                "tube_radius"
            }

            if set(parameters) - allowed:
                raise ValueError("Invalid arc parameters.")

            return {
                "start_angle": cls.number(
                    parameters.get("start_angle", 0),
                    -360, 360
                ),
                "arc_angle": cls.number(
                    parameters.get("arc_angle", 180),
                    10, 350
                ),
                "tube_radius": cls.number(
                    parameters.get("tube_radius", 0.06),
                    0.01, 0.25
                )
            }

        if shape == "curved_tube":

            allowed = {"points", "radius"}

            if set(parameters) - allowed:
                raise ValueError("Invalid tube parameters.")

            points = parameters.get("points")

            if (
                not isinstance(points, list)
                or not 2 <= len(points) <= cls.MAX_POINTS
            ):
                raise ValueError("Invalid curve points.")

            points = [
                cls.vector(point, -1, 1)
                for point in points
            ]

            for first, second in zip(points, points[1:]):

                if math.dist(first, second) < 0.001:
                    raise ValueError("Duplicate curve points.")

            return {
                "points": points,
                "radius": cls.number(
                    parameters.get("radius", 0.05),
                    0.01, 0.25
                )
            }

        if shape == "tapered_cylinder":

            allowed = {
                "top_radius",
                "bottom_radius"
            }

            if set(parameters) - allowed:
                raise ValueError("Invalid cylinder parameters.")

            return {
                "top_radius": cls.number(
                    parameters.get("top_radius", 0.35),
                    0.01, 1
                ),
                "bottom_radius": cls.number(
                    parameters.get("bottom_radius", 0.5),
                    0.01, 1
                )
            }

        if shape in {"rounded_box", "rounded_panel"}:

            if set(parameters) - {"radius"}:
                raise ValueError("Invalid rounding parameters.")

            return {
                "radius": cls.number(
                    parameters.get("radius", 0.12),
                    0.01, 0.45
                )
            }

        if shape == "lathe":

            if set(parameters) - {"profile"}:
                raise ValueError("Invalid profile parameters.")

            profile = parameters.get("profile")

            if (
                not isinstance(profile, list)
                or not 3 <= len(profile) <= cls.MAX_POINTS
            ):
                raise ValueError("Invalid lathe profile.")

            validated = []

            for point in profile:

                if (
                    not isinstance(point, list)
                    or len(point) != 2
                ):
                    raise ValueError("Invalid profile point.")

                validated.append([
                    cls.number(point[0], 0, 1),
                    cls.number(point[1], -1, 1)
                ])

            if max(p[0] for p in validated) < 0.01:
                raise ValueError("Profile has no width.")

            for first, second in zip(
                validated, validated[1:]
            ):
                if second[1] < first[1]:
                    raise ValueError(
                        "Profile must progress upward."
                    )

                if math.dist(first, second) < 0.001:
                    raise ValueError(
                        "Duplicate profile points."
                    )

            if validated[-1][1] - validated[0][1] < 0.01:
                raise ValueError("Profile has no height.")

            return {"profile": validated}

        if parameters:
            raise ValueError(
                "Unexpected parameters for geometry shape."
            )

        return {}

    @classmethod
    def validate_component(cls, component):

        if not isinstance(component, dict):
            raise ValueError("Invalid component.")

        allowed = {
            "name",
            "shape",
            "position",
            "rotation",
            "size",
            "color",
            "material",
            "parameters"
        }

        if set(component) - allowed:
            raise ValueError("Unsupported component fields.")

        shape = component.get("shape")

        if (
            not isinstance(shape, str)
            or shape not in cls.SHAPES
        ):
            raise ValueError("Unsupported geometry shape.")

        material = component.get("material", "plastic")

        if (
            not isinstance(material, str)
            or material not in cls.MATERIALS
        ):
            raise ValueError("Unsupported material.")

        return {
            "name": cls.text(
                component.get("name", "Component"),
                80
            ),
            "shape": shape,
            "position": cls.vector(
                component.get("position", [0, 0, 0]),
                -20, 20
            ),
            "rotation": cls.vector(
                component.get("rotation", [0, 0, 0]),
                -360, 360
            ),
            "size": cls.vector(
                component.get("size"),
                0.01, 20
            ),
            "color": cls.color(
                component.get("color", "#202020")
            ),
            "material": material,
            "parameters": cls.validate_parameters(
                shape,
                component.get("parameters", {})
            )
        }

    @classmethod
    def validate_structure(cls, components):

        names = set()

        for component in components:

            name = component["name"].casefold()

            if name in names:
                raise ValueError(
                    "Duplicate component names."
                )

            names.add(name)

            size = component["size"]

            if max(size) / min(size) > 500:
                raise ValueError(
                    "Excessive component proportions."
                )

        return True

    @classmethod
    def validate(cls, design):

        if not isinstance(design, dict):
            raise ValueError("Invalid AI design.")

        allowed = {
            "category",
            "summary",
            "components"
        }

        if set(design) - allowed:
            raise ValueError("Unsupported design fields.")

        components = design.get("components")

        if not isinstance(components, list):
            raise ValueError("Missing geometry components.")

        if not 1 <= len(components) <= cls.MAX_COMPONENTS:
            raise ValueError("Invalid component count.")

        validated = [
            cls.validate_component(component)
            for component in components
        ]

        cls.validate_structure(validated)

        return {
            "category": cls.text(
                design.get("category"),
                100
            ),
            "summary": cls.text(
                design.get("summary"),
                1500
            ),
            "components": validated
        }
