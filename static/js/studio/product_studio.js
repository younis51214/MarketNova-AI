

/* MARKETNOVA_UNIVERSAL_STUDIO_V2 */

import {
    buildUniversalModel
} from "./universal_geometry.js?v=20261202093448";


import * as THREE from "three";

import { OrbitControls } from
    "three/addons/controls/OrbitControls.js";

import { GLTFExporter } from
    "three/addons/exporters/GLTFExporter.js";

import { RoomEnvironment } from
    "three/addons/environments/RoomEnvironment.js";


const $ = id => document.getElementById(id);

const viewport = $("productViewport");

const form = $("productForm");

const csrfToken = document.querySelector(
    'meta[name="csrf-token"]'
).content;

let renderer;
let scene;
let camera;
let controls;
let model = null;
let configuration = null;
let currentDesign = null;

let mode = "3D";
let currentView = "perspective";
let rotating = false;
let modelSize = 3;
let busy = false;


function message(text, error = false) {

    $("studioMessage").textContent = text;

    $("studioMessage").classList.toggle(
        "error",
        error
    );
}


function initializeViewer() {

    scene = new THREE.Scene();

    scene.background = new THREE.Color("#111c2e");

    renderer = new THREE.WebGLRenderer({
        antialias: true,
        preserveDrawingBuffer: true
    });

    renderer.setPixelRatio(
        Math.min(window.devicePixelRatio || 1, 2)
    );

    renderer.outputColorSpace = THREE.SRGBColorSpace;

    renderer.toneMapping = THREE.ACESFilmicToneMapping;

    renderer.toneMappingExposure = 1.0;

    viewport.appendChild(renderer.domElement);

    const environment = new RoomEnvironment();

    const pmrem = new THREE.PMREMGenerator(renderer);

    scene.environment = pmrem.fromScene(
        environment,
        0.04
    ).texture;

    environment.dispose();

    pmrem.dispose();

    scene.add(
        new THREE.HemisphereLight(
            0xffffff,
            0x34445e,
            2
        )
    );

    const keyLight = new THREE.DirectionalLight(
        0xffffff,
        3
    );

    keyLight.position.set(5, 8, 6);

    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(
        0x9acbff,
        2
    );

    fillLight.position.set(-5, 3, -4);

    scene.add(fillLight);

    createCamera();

    new ResizeObserver(resizeViewer).observe(viewport);

    renderer.setAnimationLoop(() => {

        if (controls) {

            controls.update();

        }

        renderer.render(scene, camera);

    });
}


function createCamera() {

    if (controls) {

        controls.dispose();

    }

    const aspect =
        Math.max(viewport.clientWidth, 1) /
        Math.max(viewport.clientHeight, 1);

    if (mode === "2D") {

        const size = modelSize * 0.8;

        camera = new THREE.OrthographicCamera(
            -size * aspect,
            size * aspect,
            size,
            -size,
            0.01,
            200
        );

    } else {

        camera = new THREE.PerspectiveCamera(
            40,
            aspect,
            0.01,
            200
        );

    }

    camera.position.set(5, 4, 7);

    controls = new OrbitControls(
        camera,
        renderer.domElement
    );

    controls.enableDamping = true;

    controls.enableRotate = mode === "3D";

    controls.enablePan = true;

    controls.minDistance = 0.5;

    controls.maxDistance = 100;

    controls.minZoom = 0.2;

    controls.maxZoom = 8;

    controls.autoRotate = rotating && mode === "3D";

    controls.autoRotateSpeed = 1.5;

    controls.target.set(0, 0, 0);

    resizeViewer();

    setView(currentView);
}


function resizeViewer() {

    if (!renderer || !camera) return;

    const width = Math.max(viewport.clientWidth, 1);

    const height = Math.max(viewport.clientHeight, 1);

    renderer.setSize(width, height, false);

    const aspect = width / height;

    if (camera.isPerspectiveCamera) {

        camera.aspect = aspect;

    } else {

        const size = modelSize * 0.8;

        camera.left = -size * Math.max(aspect, 1);

        camera.right = size * Math.max(aspect, 1);

        camera.top = size / Math.min(aspect, 1);

        camera.bottom = -size / Math.min(aspect, 1);

    }

    camera.updateProjectionMatrix();
}


function setView(view) {

    if (!camera || !controls) return;

    const distance = modelSize * 2.8;

    const positions = {

        front: [0, 0, distance],

        back: [0, 0, -distance],

        left: [-distance, 0, 0],

        right: [distance, 0, 0],

        top: [0, distance, 0.001],

        bottom: [0, -distance, 0.001],

        perspective: [
            distance * 0.65,
            distance * 0.4,
            distance * 0.85
        ]
    };

    if (!positions[view]) return;

    currentView = view;

    camera.position.set(...positions[view]);

    camera.zoom = 1;

    camera.updateProjectionMatrix();

    controls.target.set(0, 0, 0);

    controls.update();

    document.querySelectorAll("[data-view]").forEach(
        button => {

            button.classList.toggle(
                "active",
                button.dataset.view === view
            );

        }
    );
}


function setMode(nextMode) {

    mode = nextMode;

    rotating = false;

    $("rotateModel").textContent = "Auto Rotate";

    $("rotateModel").disabled = mode === "2D";

    $("view3D").classList.toggle(
        "active",
        mode === "3D"
    );

    $("view2D").classList.toggle(
        "active",
        mode === "2D"
    );

    currentView = mode === "2D"
        ? "front"
        : "perspective";

    createCamera();
}


function disposeModel(group) {

    if (!group) return;

    const materials = new Set();

    const textures = new Set();

    group.traverse(object => {

        if (object.geometry) {

            object.geometry.dispose();

        }

        if (object.material) {

            const list = Array.isArray(object.material)
                ? object.material
                : [object.material];

            list.forEach(material => {

                materials.add(material);

                if (material.map) {

                    textures.add(material.map);

                }

            });

        }

    });

    textures.forEach(texture => texture.dispose());

    materials.forEach(material => material.dispose());

    scene.remove(group);
}


function addMesh(group, geometry, material, x, y, z) {

    const mesh = new THREE.Mesh(
        geometry,
        material
    );

    mesh.position.set(x, y, z);

    group.add(mesh);

    return mesh;
}


function fitText(context, text, maximumWidth, size) {

    let fontSize = size;

    while (fontSize > 14) {

        context.font = `bold ${fontSize}px Arial`;

        if (
            context.measureText(text).width
            <= maximumWidth
        ) break;

        fontSize -= 2;

    }

    return fontSize;
}


function createLabel(product, design) {

    const canvas = document.createElement("canvas");

    canvas.width = 1024;

    canvas.height = 512;

    const context = canvas.getContext("2d");

    context.fillStyle = design.primary_color;

    context.fillRect(0, 0, 1024, 512);

    context.strokeStyle = design.secondary_color;

    context.lineWidth = 8;

    context.strokeRect(20, 20, 984, 472);

    context.fillStyle = design.secondary_color;

    context.textAlign = "center";

    fitText(
        context,
        product.business,
        880,
        66
    );

    context.fillText(
        product.business,
        512,
        140,
        880
    );

    fitText(
        context,
        product.name,
        880,
        84
    );

    context.fillText(
        product.name,
        512,
        270,
        880
    );

    context.font = "30px Arial";

    context.fillText(
        design.style.toUpperCase() + " COLLECTION",
        512,
        400,
        880
    );

    const texture = new THREE.CanvasTexture(canvas);

    texture.colorSpace = THREE.SRGBColorSpace;

    texture.anisotropy = Math.min(
        renderer.capabilities.getMaxAnisotropy(),
        8
    );

    return new THREE.MeshStandardMaterial({

        map: texture,

        roughness: 0.65,

        metalness: 0

    });
}


function buildLegacyModel(result) {

    const design = result.design;

    const product = result.product;

    const { width: w, height: h, depth: d } =
        design.dimensions;

    const properties = design.material_properties;

    const group = new THREE.Group();

    group.name = "MarketNova Product Concept";

    const body = new THREE.MeshPhysicalMaterial({

        color: design.primary_color,

        metalness: properties.metalness,

        roughness: properties.roughness,

        transmission: properties.transmission,

        thickness: 0.3,

        opacity: properties.opacity,

        transparent: properties.opacity < 1,

        clearcoat: 0.5

    });

    const accent = new THREE.MeshStandardMaterial({

        color: design.secondary_color,

        metalness: 0.65,

        roughness: 0.28

    });

    const label = createLabel(product, design);

    let labelY = 0;

    let labelHeight = h * 0.38;

    let cylindrical = false;

    switch (design.shape) {

        case "perfume_bottle":

            addMesh(
                group,
                new THREE.BoxGeometry(w, h * 0.76, d),
                body,
                0, -h * 0.12, 0
            );

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w * 0.19,
                    w * 0.19,
                    h * 0.08,
                    48
                ),
                accent,
                0, h * 0.30, 0
            );

            addMesh(
                group,
                new THREE.BoxGeometry(
                    w * 0.55,
                    h * 0.16,
                    d * 0.65
                ),
                accent,
                0, h * 0.42, 0
            );

            labelY = -h * 0.12;

            break;


        case "beverage_can":

            cylindrical = true;

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.94,
                    96
                ),
                body,
                0, 0, 0
            );

            for (const direction of [-1, 1]) {

                addMesh(
                    group,
                    new THREE.CylinderGeometry(
                        w * 0.49,
                        w * 0.49,
                        h * 0.03,
                        96
                    ),
                    accent,
                    0,
                    direction * h * 0.485,
                    0
                );

            }

            break;


        case "cosmetic_jar":

            cylindrical = true;

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.72,
                    96
                ),
                body,
                0, -h * 0.14, 0
            );

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.28,
                    96
                ),
                accent,
                0, h * 0.36, 0
            );

            labelY = -h * 0.14;

            break;


        case "product_box":

            addMesh(
                group,
                new THREE.BoxGeometry(w, h, d),
                body,
                0, 0, 0
            );

            addMesh(
                group,
                new THREE.BoxGeometry(
                    w * 1.002,
                    h * 0.06,
                    d * 1.002
                ),
                accent,
                0, -h * 0.44, 0
            );

            break;


        case "product_bottle":

            cylindrical = true;

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.68,
                    96
                ),
                body,
                0, -h * 0.16, 0
            );

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w * 0.23,
                    w / 2,
                    h * 0.16,
                    96
                ),
                body,
                0, h * 0.26, 0
            );

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w * 0.24,
                    w * 0.24,
                    h * 0.16,
                    64
                ),
                accent,
                0, h * 0.42, 0
            );

            labelY = -h * 0.16;

            break;


        case "product_container":

            cylindrical = true;

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.82,
                    96
                ),
                body,
                0, -h * 0.09, 0
            );

            addMesh(
                group,
                new THREE.CylinderGeometry(
                    w / 2,
                    w / 2,
                    h * 0.18,
                    96
                ),
                accent,
                0, h * 0.41, 0
            );

            labelY = -h * 0.09;

            break;


        default:

            body.dispose();

            accent.dispose();

            label.map.dispose();

            label.dispose();

            throw new Error(
                "Unsupported product geometry."
            );

    }

    if (cylindrical) {

        const radius = w / 2 + 0.002;

        addMesh(
            group,
            new THREE.CylinderGeometry(
                radius,
                radius,
                labelHeight,
                96,
                1,
                true,
                -Math.PI / 3,
                Math.PI * 2 / 3
            ),
            label,
            0, labelY, 0
        );

    } else {

        addMesh(
            group,
            new THREE.PlaneGeometry(
                w * 0.85,
                labelHeight
            ),
            label,
            0,
            labelY,
            d / 2 + 0.002
        );

    }

    disposeModel(model);

    model = group;

    scene.add(model);

    modelSize = Math.max(w, h, d);

    currentDesign = result;

    $("viewerPlaceholder").hidden = true;

    $("downloadPNG").disabled = false;

    $("downloadGLB").disabled = false;

    $("viewerStatus").textContent = "Design Ready";

    createCamera();

    renderSummary(result);
}


function renderSummary(result) {

    const details = $("designDetails");

    details.replaceChildren();

    const fields = {

        Business: result.product.business,

        Product: result.product.name,

        Category: result.product.category,

        Description: result.product.description,

        Audience: result.product.audience,

        Material: result.design.material,

        Style: result.design.style,

        "Generation Method": "Procedural 3D concept",

        Dimensions: Object.values(
            result.design.dimensions
        ).join(" × ") + " relative units"

    };

    Object.entries(fields).forEach(([key, value]) => {

        const line = document.createElement("div");

        const label = document.createElement("strong");

        label.textContent = key + ": ";

        line.append(
            label,
            document.createTextNode(String(value))
        );

        details.appendChild(line);

    });

    const note = document.createElement("p");

    note.textContent =
        "Concept model based on supported geometry. " +
        "Not manufacturing CAD or AI-generated imagery.";

    details.appendChild(note);
}


async function loadConfiguration() {

    const response = await fetch(
        "/api/product-studio/config",
        {
            credentials: "same-origin",
            cache: "no-store"
        }
    );

    if (!response.ok) {

        throw new Error(
            "Unable to load studio configuration."
        );

    }

    configuration = await response.json();

    if (!configuration.success) {

        throw new Error(
            "Invalid studio configuration."
        );

    }

    applyCategoryDefaults();
}



    function applyCategoryDefaults() {

        return;

    }

    function applyLegacyCategoryDefaults() {
    

    if (!configuration) return;

    const category = configuration.categories[
        $("category").value
    ];

    if (!category) return;

    $("width").value = category.width;

    $("height").value = category.height;

    $("depth").value = category.depth;

    $("material").value = category.material;
}


function getPayload() {

    const prompt = $("productPrompt").value.trim();

    const advanced = $("advancedCustomization");

    if (!advanced.open) {

        if (!prompt) {
            throw new Error("Describe your product first.");
        }

        return { prompt };
    }

    const payload = Object.fromEntries(
        new FormData(form).entries()
    );

    delete payload.prompt;

    for (const key of [
        "business", "product", "description", "audience"
    ]) {
        if (!String(payload[key] || "").trim()) {
            throw new Error(
                "Complete the advanced product fields or close Advanced Customization."
            );
        }
    }

    return payload;
}


async function generateDesign(event) {

    event.preventDefault();

    if (busy) return;

    if (!renderer || !configuration) {

        message(
            "Studio is not ready. Refresh and try again.",
            true
        );

        return;

    }

    busy = true;

    $("generateDesign").disabled = true;

    $("generateDesign").textContent = "Generating...";

    $("viewerStatus").textContent = "Processing";

    message("AI is understanding your product and preparing its geometry...");

    try {

        const response = await fetch(
            "/api/product-studio/universal-generate",
            {

                method: "POST",

                credentials: "same-origin",

                cache: "no-store",

                headers: {

                    "Content-Type": "application/json",

                    "X-CSRFToken": csrfToken

                },

                body: JSON.stringify(getPayload()),

                signal: AbortSignal.timeout(420000)

            }
        );

        const result = await response.json().catch(
            () => null
        );

        if (!response.ok || !result?.success) {

            throw new Error(
                result?.message ||
                `Request failed (${response.status}).`
            );

        }

        buildModel(result);

        message(
            "Product concept generated successfully."
        );

    } catch (error) {

        message(error.message, true);

        $("viewerStatus").textContent = "Request Failed";

    } finally {

        busy = false;

        $("generateDesign").disabled = false;

        $("generateDesign").textContent =
            "Generate Product";

    }
}


function loadSample() {

    $("productPrompt").value =
        "Design premium wireless over-ear headphones for NovaSound with a slim adjustable headband, realistic soft leather ear cushions, matte black surfaces, metallic gold accents, refined proportions and professional luxury finishing.";

    $("advancedCustomization").open = false;

    updatePromptCounter();

    $("business").value = "NovaSound";

    $("product").value = "Premium Wireless Headphones";

    $("category").value = "Automatic AI Detection";

    $("description").value =
        "Premium wireless over-ear headphones with a curved padded headband, symmetrical cushioned ear cups and black and gold styling.";

    $("audience").value =
        "Premium lifestyle customers";

    $("style").value = "luxury";

    $("primary_color").value = "#101820";

    $("secondary_color").value = "#D4AF37";

    applyCategoryDefaults();

    message("Sample product loaded.");
}


function downloadBlob(blob, filename) {

    const url = URL.createObjectURL(blob);

    const anchor = document.createElement("a");

    anchor.href = url;

    anchor.download = filename;

    document.body.appendChild(anchor);

    anchor.click();

    anchor.remove();

    setTimeout(
        () => URL.revokeObjectURL(url),
        30000
    );
}


function downloadPNG() {

    if (!model) return;

    renderer.render(scene, camera);

    renderer.domElement.toBlob(blob => {

        if (!blob) {

            message("Image export failed.", true);

            return;

        }

        downloadBlob(
            blob,
            "marketnova-product.png"
        );

    }, "image/png");
}


async function downloadGLB() {

    if (!model) return;

    $("downloadGLB").disabled = true;

    try {

        const exporter = new GLTFExporter();

        const data = await exporter.parseAsync(
            model,
            {
                binary: true,
                onlyVisible: true
            }
        );

        downloadBlob(
            new Blob(
                [data],
                { type: "model/gltf-binary" }
            ),
            "marketnova-product.glb"
        );

        message("3D model exported successfully.");

    } catch (error) {

        message("3D export failed.", true);

    } finally {

        $("downloadGLB").disabled = false;

    }
}


function zoom(factor) {

    if (!camera || !model) return;

    if (camera.isOrthographicCamera) {

        camera.zoom = THREE.MathUtils.clamp(
            camera.zoom * factor,
            0.2,
            8
        );

        camera.updateProjectionMatrix();

    } else {

        const direction = camera.position.clone()
            .sub(controls.target);

        const distance = THREE.MathUtils.clamp(
            direction.length() / factor,
            controls.minDistance,
            controls.maxDistance
        );

        camera.position.copy(
            controls.target.clone().add(
                direction.normalize()
                    .multiplyScalar(distance)
            )
        );

    }

    controls.update();
}


function updatePromptCounter() {

    $("promptCounter").textContent =
        $("productPrompt").value.length + " / 1500";
}

async function initialize() {

    try {

        initializeViewer();

        await loadConfiguration();

        $("productPrompt").addEventListener(
            "input",
            updatePromptCounter
        );

        updatePromptCounter();

        form.addEventListener(
            "submit",
            generateDesign
        );

        $("category").addEventListener(
            "change",
            applyCategoryDefaults
        );

        $("loadSample").addEventListener(
            "click",
            loadSample
        );

        $("view3D").addEventListener(
            "click",
            () => setMode("3D")
        );

        $("view2D").addEventListener(
            "click",
            () => setMode("2D")
        );

        document.querySelectorAll("[data-view]")
            .forEach(button => {

                button.addEventListener(
                    "click",
                    () => setView(button.dataset.view)
                );

            });

        $("rotateModel").addEventListener(
            "click",
            () => {

                if (!model || mode !== "3D") return;

                rotating = !rotating;

                controls.autoRotate = rotating;

                $("rotateModel").textContent = rotating
                    ? "Stop Rotation"
                    : "Auto Rotate";

            }
        );

        $("zoomIn").addEventListener(
            "click",
            () => zoom(1.2)
        );

        $("zoomOut").addEventListener(
            "click",
            () => zoom(1 / 1.2)
        );

        $("resetView").addEventListener(
            "click",
            () => setView(
                mode === "2D" ? "front" : "perspective"
            )
        );

        $("downloadPNG").addEventListener(
            "click",
            downloadPNG
        );

        $("downloadGLB").addEventListener(
            "click",
            downloadGLB
        );

        message("Product Studio ready.");

    } catch (error) {

        $("generateDesign").disabled = true;

        $("viewerStatus").textContent = "Unavailable";

        message(
            "Studio initialization failed: " +
            error.message,
            true
        );

    }
}

initialize();


function buildModel(result) {

    if (
        result.generation_method !== "ai_procedural"
    ) {

        return buildLegacyModel(result);

    }

    const newModel = buildUniversalModel(result);

    if (model) {

        scene.remove(model);

        disposeModel(model);

    }

    model = newModel;

    $("category").value = result.design.category;

    for (const key of [
        "business",
        "product",
        "description",
        "audience",
        "primary_color",
        "secondary_color"
    ]) {

        if (typeof result.product[key] === "string") {
            $(key).value = result.product[key];
        }
    }

    const style = result.product.style;

    if (Array.from($("style").options).some(
        option => option.value === style
    )) {
        $("style").value = style;
    }

    scene.add(model);

    modelSize = 3;

    currentDesign = result;

    $("viewerPlaceholder").hidden = true;

    $("downloadPNG").disabled = false;

    $("downloadGLB").disabled = false;

    $("viewerStatus").textContent =
        "AI Concept Model Ready";

    setView("perspective");

    const details = $("designDetails");

    details.replaceChildren();

    const fields = [

        ["Product", result.product.product],

        ["Business", result.product.business],

        ["Detected category", result.design.category],

        ["Components", result.component_count],

        ["Generation", "Gemini AI-assisted geometry"],

        ["Design summary", result.design.summary],

        [
            "Accuracy",
            "Conceptual model, not engineering CAD"
        ]

    ];

    for (const [label, value] of fields) {

        const row = document.createElement("div");

        const heading = document.createElement("strong");

        heading.textContent = label + ": ";

        const content = document.createElement("span");

        content.textContent = String(value ?? "");

        row.append(heading, content);

        details.append(row);

    }

}

