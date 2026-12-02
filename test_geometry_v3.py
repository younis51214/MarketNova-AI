import json
from pathlib import Path

from services.ai_geometry_validator import AIGeometryValidator as V
from services.universal_product_engine import UniversalProductEngine as E

assert E.VERSION == "3.0.0"
assert len(V.SHAPES) == 14
assert V.MAX_COMPONENTS == 100

parameters = {
    "partial_arc": {
        "start_angle": 0,
        "arc_angle": 180,
        "tube_radius": 0.06
    },
    "curved_tube": {
        "points": [[-1,0,0],[0,1,0],[1,0,0]],
        "radius": 0.05
    },
    "tapered_cylinder": {
        "top_radius": 0.35,
        "bottom_radius": 0.5
    },
    "lathe": {
        "profile": [[0,-1],[0.5,-1],[0.5,1],[0,1]]
    }
}

components = []

for i, shape in enumerate(sorted(V.SHAPES)):

    component = V.validate_component({
        "name": shape,
        "shape": shape,
        "position": [i % 5 * 2, i // 5 * 2, 0],
        "rotation": [0,0,0],
        "size": [1.5,1.5,0.5],
        "color": "#202020",
        "material": "plastic",
        "parameters": parameters.get(shape, {})
    })

    components.append(component)

    print("PASS:", shape)

design = V.validate({
    "category": "Geometry Test",
    "summary": "Offline geometry verification",
    "components": components
})

invalid_tests = [
    ("partial_arc", {"arc_angle": 360}),
    ("partial_arc", {"tube_radius": -1}),
    ("curved_tube", {"points": [[0,0,0],[0,0,0]]}),
    ("lathe", {"profile": [[0,1],[1,0],[0,-1]]}),
    ("box", {"unknown": True})
]

for shape, params in invalid_tests:

    try:
        V.validate_parameters(shape, params)
    except ValueError:
        print("REJECTED CORRECTLY:", shape, params)
    else:
        raise AssertionError("Invalid geometry accepted.")

folder = Path("instance/product_studio")
folder.mkdir(parents=True, exist_ok=True)

result = {
    "success": True,
    "generation_method": "ai_procedural",
    "engine_version": E.VERSION,
    "design": design,
    "component_count": len(components)
}

(folder / "geometry_v3_test.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("=" * 50)
print("14/14 GEOMETRY VALIDATION TESTS PASSED")
print("5/5 INVALID PARAMETER TESTS PASSED")
print("OFFLINE TEST DATA CREATED")
print("=" * 50)
