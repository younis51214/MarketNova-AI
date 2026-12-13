"use strict";

const get = id => document.getElementById(id);

const form = get("imageForm");
const prompt = get("productPrompt");
const image = get("generatedImage");
const status = get("status");
const generate = get("generateButton");
const regenerate = get("regenerateButton");
const download = get("downloadButton");
const loading = get("loading");
const placeholder = get("placeholder");
const example = get("exampleButton");

let imageURL = null;
let lastPrompt = "";
let busy = false;

function updateCounter() {
    get("characterCount").textContent = prompt.value.length;
}

prompt.addEventListener("input", updateCounter);

example.addEventListener("click", () => {
    prompt.value =
        "Photorealistic premium NovaSound wireless over-ear " +
        "headphones with matte black surfaces, metallic gold " +
        "accents, soft leather ear cushions, elegant curved " +
        "headband, professional studio lighting and luxury " +
        "commercial product photography.";
    updateCounter();
});

async function generateImage(text) {

    if (busy) return;

    text = text.trim();

    if (text.length < 10 || text.length > 1500) {
        status.textContent = "Enter 10 to 1500 characters.";
        return;
    }

    busy = true;
    generate.disabled = true;
    regenerate.disabled = true;
    download.disabled = true;
    example.disabled = true;
    prompt.disabled = true;

    placeholder.hidden = true;
    image.hidden = true;
    loading.hidden = false;

    status.textContent = "Generating realistic product image...";

    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(), 180000
    );

    let nextURL = null;

    try {

        const csrf = document.querySelector(
            'meta[name="csrf-token"]'
        ).content;

        const response = await fetch(
            "/api/product-studio/generate-image",
            {
                method: "POST",
                credentials: "same-origin",
                cache: "no-store",
                signal: controller.signal,
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrf
                },
                body: JSON.stringify({prompt: text})
            }
        );

        if (!response.ok) {

            const result = await response.json().catch(
                () => ({})
            );

            throw new Error(
                result.message ||
                "Image generation unavailable."
            );
        }

        const blob = await response.blob();

        if (blob.type !== "image/png") {
            throw new Error("Invalid image response.");
        }

        nextURL = URL.createObjectURL(blob);

        const testImage = new Image();
        testImage.src = nextURL;
        await testImage.decode();

        if (imageURL) URL.revokeObjectURL(imageURL);

        imageURL = nextURL;
        nextURL = null;

        image.src = imageURL;
        image.hidden = false;

        lastPrompt = text;

        status.textContent =
            "Image generated successfully - " +
            testImage.naturalWidth + " x " +
            testImage.naturalHeight;

    } catch (error) {

        status.textContent =
            error.name === "AbortError"
                ? "Generation timed out. Try again later."
                : error.message;

        if (imageURL) {
            image.hidden = false;
        } else {
            placeholder.hidden = false;
        }

    } finally {

        clearTimeout(timeout);

        if (nextURL) URL.revokeObjectURL(nextURL);

        busy = false;
        loading.hidden = true;
        generate.disabled = false;
        example.disabled = false;
        prompt.disabled = false;
        regenerate.disabled = !imageURL;
        download.disabled = !imageURL;
    }
}

form.addEventListener("submit", event => {
    event.preventDefault();
    generateImage(prompt.value);
});

regenerate.addEventListener("click", () => {
    generateImage(lastPrompt);
});

download.addEventListener("click", () => {

    if (!imageURL) return;

    const link = document.createElement("a");

    link.href = imageURL;
    link.download = "MarketNova_Product_" + Date.now() + ".png";

    document.body.appendChild(link);
    link.click();
    link.remove();
});
