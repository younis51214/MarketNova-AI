import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();

const vendor = path.join(
    root,
    "static/vendor/three/node_modules/three"
);

const threeURL = pathToFileURL(
    path.join(vendor, "build/three.module.js")
).href;

const roundedURL = pathToFileURL(
    path.join(
        vendor,
        "examples/jsm/geometries/RoundedBoxGeometry.js"
    )
).href;

let source = fs.readFileSync(
    "static/js/studio/universal_geometry.js",
    "utf8"
);

source = source.replace(
    /from\s+["']three["']/g,
    `from "${threeURL}"`
);

source = source.replace(
    /from\s+["']three\/addons\/geometries\/RoundedBoxGeometry\.js["']/g,
    `from "${roundedURL}"`
);

const moduleURL =
    "data:text/javascript;base64," +
    Buffer.from(source).toString("base64");

const renderer = await import(moduleURL);

const result = JSON.parse(
    fs.readFileSync(
        "instance/product_studio/geometry_v3_test.json",
        "utf8"
    )
);

const model = renderer.buildUniversalModel(result);

let count = 0;
let vertices = 0;

try {

    model.traverse(object => {

        if (!object.isMesh) return;

        const geometry = object.geometry;
        const positions = geometry.attributes.position;

        if (!positions || positions.count === 0) {
            throw new Error("Empty geometry.");
        }

        for (const value of positions.array) {

            if (!Number.isFinite(value)) {
                throw new Error("Invalid vertex.");
            }
        }

        geometry.computeBoundingBox();

        const bounds = geometry.boundingBox;

        for (const axis of ["x", "y", "z"]) {

            if (
                !Number.isFinite(bounds.min[axis]) ||
                !Number.isFinite(bounds.max[axis]) ||
                bounds.max[axis] <= bounds.min[axis]
            ) {
                throw new Error("Invalid geometry bounds.");
            }
        }

        count++;
        vertices += positions.count;

        console.log(
            "PASS:",
            object.name,
            "| Vertices:",
            positions.count
        );
    });

    if (count !== 14) {
        throw new Error("Unexpected mesh count.");
    }

    console.log("========================================");
    console.log("14/14 THREE.JS GEOMETRY TESTS PASSED");
    console.log("Total meshes:", count);
    console.log("Total vertices:", vertices);
    console.log("ADVANCED RENDERER TEST PASSED");
    console.log("========================================");

} finally {

    renderer.disposeUniversalModel(model);
}
