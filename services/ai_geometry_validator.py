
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
            raise ValueError("Non-finite numeric value.")

        if not minimum <= value <= maximum:
            raise ValueError("Numeric value out of range.")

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

        value = " ".join(value.split())

        if not value or len(value) > maximum:
            raise ValueError("Invalid text length.")

        if any(ord(char) < 32 for char in value):
            raise ValueError("Invalid text characters.")

        return value

    @staticmethod
    def color(value):

        if not isinstance(value, str):
            raise ValueError("Invalid color.")

        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Invalid hexadecimal color.")

        return value.upper()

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

        if not isinstance(shape, str) or shape not in cls.SHAPES:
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
                -20,
                20
            ),
            "rotation": cls.vector(
                component.get("rotation", [0, 0, 0]),
                -360,
                360
            ),
            "size": cls.vector(
                component.get("size"),
                0.01,
                20
            ),
            "color": cls.color(
                component.get("color", "#202020")
            ),
            "material": material,
            "parameters": cls.validate_parameters(
                shape, component.get("parameters", {})
            )
        }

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

        names = set()

        for component in validated:

            name = component["name"].casefold()

            if name in names:
                raise ValueError("Duplicate component names.")

            names.add(name)

            size = component["size"]

            if max(size) / min(size) > 500:
                raise ValueError("Excessive component proportions.")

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


    @classmethod
    def validate_parameters(cls, shape, parameters):

        if not isinstance(parameters, dict):
            raise ValueError("Invalid shape parameters.")

        def check_keys(allowed):
            if set(parameters) - allowed:
                raise ValueError("Unsupported shape parameters.")

        def number(key, default, minimum, maximum):
            return cls.number(
                parameters.get(key, default),
                minimum,
                maximum
            )

        if shape == "partial_arc":
            check_keys({
                "start_angle",
                "arc_angle",
                "tube_radius"
            })

            return {
                "start_angle": number(
                    "start_angle", 0, -360, 360
                ),
                "arc_angle": number(
                    "arc_angle", 180, 10, 350
                ),
                "tube_radius": number(
                    "tube_radius", 0.06, 0.01, 0.25
                )
            }

        if shape == "curved_tube":
            check_keys({"points", "radius"})

            points = parameters.get("points")

            if not isinstance(points, list):
                raise ValueError("Missing curve points.")

            if not 2 <= len(points) <= cls.MAX_POINTS:
                raise ValueError("Invalid curve point count.")

            points = [
                cls.vector(point, -1, 1)
                for point in points
            ]

            for a, b in zip(points, points[1:]):
                if math.dist(a, b) < 0.001:
                    raise ValueError("Duplicate curve points.")

            return {
                "points": points,
                "radius": number(
                    "radius", 0.05, 0.01, 0.25
                )
            }

        if shape == "tapered_cylinder":
            check_keys({
                "top_radius",
                "bottom_radius"
            })

            return {
                "top_radius": number(
                    "top_radius", 0.35, 0.01, 1
                ),
                "bottom_radius": number(
                    "bottom_radius", 0.5, 0.01, 1
                )
            }

        if shape in {"rounded_box", "rounded_panel"}:
            check_keys({"radius"})

            return {
                "radius": number(
                    "radius", 0.12, 0.01, 0.45
                )
            }

        if shape == "lathe":
            check_keys({"profile"})

            profile = parameters.get("profile")

            if not isinstance(profile, list):
                raise ValueError("Missing lathe profile.")

            if not 3 <= len(profile) <= cls.MAX_POINTS:
                raise ValueError("Invalid profile length.")

            result = []

            for point in profile:

                if not isinstance(point, list) or len(point) != 2:
                    raise ValueError("Invalid profile point.")

                result.append([
                    cls.number(point[0], 0, 1),
                    cls.number(point[1], -1, 1)
                ])

            if max(point[0] for point in result) < 0.01:
                raise ValueError("Profile has no width.")

            if result[-1][1] - result[0][1] < 0.01:
                raise ValueError("Profile has no height.")

            for a, b in zip(result, result[1:]):

                if b[1] < a[1]:
                    raise ValueError("Invalid profile order.")

                if math.dist(a, b) < 0.001:
                    raise ValueError("Duplicate profile points.")

            return {"profile": result}

        if parameters:
            raise ValueError("Unexpected shape parameters.")

        return {}
