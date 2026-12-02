
import * as THREE from "three";

import {
    RoundedBoxGeometry
} from "three/addons/geometries/RoundedBoxGeometry.js";


const MAX_COMPONENTS = 100;

const MATERIALS = Object.freeze({

    plastic: {
        metalness: 0.05,
        roughness: 0.35
    },

    metal: {
        metalness: 0.9,
        roughness: 0.25
    },

    glass: {
        metalness: 0,
        roughness: 0.1,
        transmission: 0.8,
        thickness: 0.1
    },

    rubber: {
        metalness: 0,
        roughness: 0.9
    },

    wood: {
        metalness: 0,
        roughness: 0.75
    },

    fabric: {
        metalness: 0,
        roughness: 0.95
    },

    ceramic: {
        metalness: 0.05,
        roughness: 0.2
    },

    leather: {
        metalness: 0,
        roughness: 0.7
    }

});


function validateVector(value, min, max) {

    if (!Array.isArray(value) || value.length !== 3) {

        throw new Error("Invalid geometry vector.");

    }

    for (const number of value) {

        if (
            typeof number !== "number" ||
            !Number.isFinite(number) ||
            number < min ||
            number > max
        ) {

            throw new Error("Invalid geometry value.");

        }

    }

    return value;

}


function createGeometry(shape, size, parameters = {}) {

    let geometry;

    const number = (value, fallback, min, max) => {

        const result = value ?? fallback;

        if (
            typeof result !== "number" ||
            !Number.isFinite(result) ||
            result < min ||
            result > max
        ) {
            throw new Error("Invalid geometry parameter.");
        }

        return result;
    };

    switch (shape) {

        case "box":
            geometry = new THREE.BoxGeometry(1, 1, 1);
            break;

        case "rounded_box":
        case "rounded_panel":
            geometry = new RoundedBoxGeometry(
                1, 1, 1, 4,
                number(parameters.radius, 0.12, 0.01, 0.45)
            );
            break;

        case "sphere":
        case "ellipsoid":
            geometry = new THREE.SphereGeometry(
                0.5, 48, 32
            );
            break;

        case "cylinder":
            geometry = new THREE.CylinderGeometry(
                0.5, 0.5, 1, 64
            );
            break;

        case "cone":
            geometry = new THREE.ConeGeometry(
                0.5, 1, 64
            );
            break;

        case "tapered_cylinder":
            geometry = new THREE.CylinderGeometry(
                number(parameters.top_radius, 0.35, 0.01, 1),
                number(parameters.bottom_radius, 0.5, 0.01, 1),
                1,
                64
            );
            break;

        case "torus":
            geometry = new THREE.TorusGeometry(
                0.38, 0.12, 24, 96
            );
            break;

        case "ring":
            geometry = new THREE.TorusGeometry(
                0.46, 0.04, 16, 96
            );
            break;

        case "capsule":
            geometry = new THREE.CapsuleGeometry(
                0.25, 0.5, 12, 32
            );
            break;

        case "partial_arc": {

            const startAngle = THREE.MathUtils.degToRad(
                number(parameters.start_angle, 0, -360, 360)
            );

            const arcAngle = THREE.MathUtils.degToRad(
                number(parameters.arc_angle, 180, 10, 350)
            );

            const tubeRadius = number(
                parameters.tube_radius, 0.06, 0.01, 0.25
            );

            const points = [];

            for (let i = 0; i <= 48; i++) {

                const angle = startAngle + arcAngle * i / 48;

                points.push(
                    new THREE.Vector3(
                        Math.cos(angle) * 0.5,
                        Math.sin(angle) * 0.5,
                        0
                    )
                );
            }

            const curve = new THREE.CatmullRomCurve3(
                points,
                false,
                "centripetal"
            );

            geometry = new THREE.TubeGeometry(
                curve, 96, tubeRadius, 16, false
            );

            break;
        }

        case "curved_tube": {

            const points = parameters.points;

            if (
                !Array.isArray(points) ||
                points.length < 2 ||
                points.length > 24
            ) {
                throw new Error("Invalid curve points.");
            }

            const vectors = points.map(point => {

                if (
                    !Array.isArray(point) ||
                    point.length !== 3
                ) {
                    throw new Error("Invalid curve vector.");
                }

                return new THREE.Vector3(
                    ...point.map(
                        value => number(value, 0, -1, 1)
                    )
                );
            });

            for (let i = 1; i < vectors.length; i++) {

                if (
                    vectors[i].distanceTo(vectors[i - 1])
                    < 0.001
                ) {
                    throw new Error("Duplicate curve points.");
                }
            }

            const curve = vectors.length === 2
                ? new THREE.LineCurve3(vectors[0], vectors[1])
                : new THREE.CatmullRomCurve3(
                    vectors, false, "centripetal"
                );

            geometry = new THREE.TubeGeometry(
                curve,
                96,
                number(parameters.radius, 0.05, 0.01, 0.25),
                16,
                false
            );

            break;
        }

        case "lathe": {

            const profile = parameters.profile;

            if (
                !Array.isArray(profile) ||
                profile.length < 3 ||
                profile.length > 24
            ) {
                throw new Error("Invalid lathe profile.");
            }

            const points = profile.map(point => {

                if (
                    !Array.isArray(point) ||
                    point.length !== 2
                ) {
                    throw new Error("Invalid profile point.");
                }

                return new THREE.Vector2(
                    number(point[0], 0, 0, 1),
                    number(point[1], 0, -1, 1)
                );
            });

            for (let i = 1; i < points.length; i++) {

                if (points[i].y < points[i - 1].y) {
                    throw new Error("Invalid profile order.");
                }

                if (
                    points[i].distanceTo(points[i - 1])
                    < 0.001
                ) {
                    throw new Error("Duplicate profile points.");
                }
            }

            geometry = new THREE.LatheGeometry(
                points, 64
            );

            break;
        }

        default:
            throw new Error("Unsupported geometry shape.");
    }

    try {

        geometry.computeBoundingBox();

        const dimensions = new THREE.Vector3();

        geometry.boundingBox.getSize(dimensions);

        if (
            !Number.isFinite(dimensions.x) ||
            !Number.isFinite(dimensions.y) ||
            !Number.isFinite(dimensions.z) ||
            Math.min(
                dimensions.x,
                dimensions.y,
                dimensions.z
            ) < 0.000001
        ) {
            throw new Error("Invalid geometry dimensions.");
        }

        geometry.center();

        geometry.scale(
            size[0] / dimensions.x,
            size[1] / dimensions.y,
            size[2] / dimensions.z
        );

        geometry.computeVertexNormals();
        geometry.computeBoundingBox();
        geometry.computeBoundingSphere();

        return geometry;

    } catch (error) {

        geometry.dispose();
        throw error;
    }
}


function createMaterial(component) {

    if (
        typeof component.color !== "string" ||
        !/^#[0-9a-fA-F]{6}$/.test(component.color)
    ) {

        throw new Error("Invalid material color.");

    }

    if (!Object.hasOwn(MATERIALS, component.material)) {

        throw new Error("Unsupported material.");

    }

    const settings = MATERIALS[component.material];

    return new THREE.MeshPhysicalMaterial({

        color: new THREE.Color(component.color),

        ...settings,

        clearcoat: 0.15,

        clearcoatRoughness: 0.3

    });

}


export function disposeUniversalModel(model) {

    if (!model) return;

    model.traverse((object) => {

        if (object.geometry) {

            object.geometry.dispose();

        }

        if (object.material) {

            const materials = Array.isArray(object.material)
                ? object.material
                : [object.material];

            for (const material of materials) {

                material.dispose();

            }

        }

    });

}


export function buildUniversalModel(result) {

    if (
        !result ||
        result.success !== true ||
        result.generation_method !== "ai_procedural"
    ) {

        throw new Error("Invalid AI generation result.");

    }

    const components = result.design?.components;

    if (
        !Array.isArray(components) ||
        components.length < 1 ||
        components.length > MAX_COMPONENTS
    ) {

        throw new Error("Invalid AI component count.");

    }

    const group = new THREE.Group();

    group.name = "MarketNovaUniversalProduct";

    try {

        for (const component of components) {

            const position = validateVector(
                component.position, -20, 20
            );

            const rotation = validateVector(
                component.rotation, -360, 360
            );

            const size = validateVector(
                component.size, 0.01, 20
            );

            const material = createMaterial(component);

            let geometry;

            try {

                geometry = createGeometry(component.shape, size, component.parameters ?? {});

            } catch (error) {

                material.dispose();

                throw error;

            }

            const mesh = new THREE.Mesh(
                geometry,
                material
            );

            mesh.name = String(
                component.name || "Component"
            ).slice(0, 80);

            mesh.position.set(...position);

            mesh.rotation.set(

                THREE.MathUtils.degToRad(rotation[0]),

                THREE.MathUtils.degToRad(rotation[1]),

                THREE.MathUtils.degToRad(rotation[2])

            );

            mesh.castShadow = true;

            mesh.receiveShadow = true;

            group.add(mesh);

        }

        group.updateMatrixWorld(true);

        const bounds = new THREE.Box3().setFromObject(
            group
        );

        const center = bounds.getCenter(
            new THREE.Vector3()
        );

        const dimensions = bounds.getSize(
            new THREE.Vector3()
        );

        const largestDimension = Math.max(
            dimensions.x,
            dimensions.y,
            dimensions.z
        );

        if (
            !Number.isFinite(largestDimension) ||
            largestDimension <= 0
        ) {

            throw new Error("Invalid model dimensions.");

        }

        for (const mesh of group.children) {

            mesh.position.sub(center);

        }

        group.scale.setScalar(
            3 / largestDimension
        );

        group.updateMatrixWorld(true);

        group.userData = {

            generationMethod: "ai_procedural",

            category: String(
                result.design.category || "Product"
            ).slice(0, 100),

            componentCount: components.length,

            conceptualModel: true

        };

        return group;

    } catch (error) {

        disposeUniversalModel(group);

        throw error;

    }

}
