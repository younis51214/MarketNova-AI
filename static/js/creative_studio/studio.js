"use strict";

const $ = id => document.getElementById(id);

const form = $("creativeForm");
const canvas = $("posterCanvas");
const ctx = canvas.getContext("2d");

let photo = null;
let photoURL = null;
let photoRequest = 0;

function wrapText(text, x, y, width, lineHeight, maxLines) {

    const words = String(text).split(/\s+/);
    const lines = [];
    let line = "";

    for (const word of words) {

        const candidate = line ? line + " " + word : word;

        if (ctx.measureText(candidate).width > width && line) {
            lines.push(line);
            line = word;
        } else {
            line = candidate;
        }
    }

    if (line) lines.push(line);

    const visible = lines.slice(0, maxLines);

    if (lines.length > maxLines) {
        visible[visible.length - 1] += "...";
    }

    visible.forEach((value, index) => {
        ctx.fillText(
            value,
            x,
            y + index * lineHeight,
            width
        );
    });
}


function renderPoster() {

    const size = Number($("resolution").value);

    if (![1080, 1920, 2160, 3840].includes(size)) return;

    canvas.width = size;
    canvas.height = size;

    ctx.save();
    ctx.scale(size / 1080, size / 1080);

    const theme = $("posterTemplate").value;
    const accent = $("accentColor").value;
    const background = $("backgroundColor").value;
    const foreground = theme === "minimal"
        ? "#172033" : "#ffffff";

    const gradient = ctx.createLinearGradient(
        0, 0, 1080, 1080
    );

    gradient.addColorStop(0, background);

    gradient.addColorStop(
        1,
        theme === "modern" ? "#4338ca" :
        theme === "commercial" ? "#1d4ed8" :
        theme === "minimal" ? "#e2e8f0" :
        "#080c14"
    );

    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 1080, 1080);

    ctx.strokeStyle = accent;
    ctx.lineWidth = 3;
    ctx.strokeRect(30, 30, 1020, 1020);

    ctx.fillStyle = accent;
    ctx.fillRect(70, 75, 110, 6);

    ctx.font = "bold 28px Arial";
    ctx.fillText(
        form.elements.business.value || "YOUR BRAND",
        70, 130, 940
    );

    const frame = {
        x: 70,
        y: 175,
        w: 940,
        h: 560
    };

    ctx.save();

    ctx.beginPath();
    ctx.roundRect(
        frame.x, frame.y, frame.w, frame.h, 24
    );
    ctx.clip();

    if (photo) {

        const fit = $("photoFit").value;

        const scale = (
            fit === "cover" ? Math.max : Math.min
        )(
            frame.w / photo.naturalWidth,
            frame.h / photo.naturalHeight
        ) * Number($("photoZoom").value);

        const w = photo.naturalWidth * scale;
        const h = photo.naturalHeight * scale;

        const x = frame.x + (frame.w - w) / 2
            + Number($("photoX").value);

        const y = frame.y + (frame.h - h) / 2
            + Number($("photoY").value);

        ctx.filter =
            "brightness(" +
            $("photoBrightness").value +
            "%) contrast(" +
            $("photoContrast").value + "%)";

        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";

        ctx.drawImage(photo, x, y, w, h);

        ctx.filter = "none";

    } else {

        ctx.fillStyle = "#243247";
        ctx.fillRect(
            frame.x, frame.y, frame.w, frame.h
        );

        ctx.fillStyle = "#94a3b8";
        ctx.font = "32px Arial";
        ctx.textAlign = "center";

        ctx.fillText(
            "Upload your product photo",
            540, 465
        );
    }

    ctx.restore();

    ctx.fillStyle = foreground;
    ctx.font = "bold 50px Arial";

    wrapText(
        $("posterHeadline").value ||
        form.elements.product.value ||
        "Discover Something Extraordinary",
        70, 820, 940, 58, 2
    );

    ctx.fillStyle = accent;
    ctx.font = "30px Arial";

    wrapText(
        $("posterSlogan").value ||
        "Designed for excellence",
        70, 960, 940, 36, 2
    );

    ctx.restore();

    $("downloadPNG").disabled = !photo;
    $("downloadJPG").disabled = !photo;
}

$("productPhoto").addEventListener("change", event => {

    const file = event.target.files[0];
    const requestID = ++photoRequest;

    if (!file) return;

    if (
        !["image/jpeg", "image/png", "image/webp"].includes(file.type) ||
        file.size > 10 * 1024 * 1024
    ) {
        $("posterStatus").textContent =
            "Choose a JPG, PNG or WebP image under 10 MB.";
        return;
    }

    const url = URL.createObjectURL(file);
    const image = new Image();

    image.onload = () => {

        if (requestID !== photoRequest) {
            URL.revokeObjectURL(url);
            return;
        }

        if (
            !image.naturalWidth ||
            !image.naturalHeight ||
            image.naturalWidth * image.naturalHeight > 25000000
        ) {
            URL.revokeObjectURL(url);
            $("posterStatus").textContent =
                "Image dimensions are too large.";
            return;
        }

        if (photoURL) URL.revokeObjectURL(photoURL);

        photoURL = url;
        photo = image;

        $("posterStatus").textContent =
            "Product photo loaded successfully.";

        renderPoster();
    };

    image.onerror = () => {
        URL.revokeObjectURL(url);
        if (requestID === photoRequest) {
            $("posterStatus").textContent =
                "Unable to open this image.";
        }
    };

    image.src = url;
});

const fields = {
    description: "Product Description",
    headline: "Advertising Headline",
    slogan: "Brand Slogan",
    advertisement: "Advertising Content",
    social_caption: "Social Media Caption",
    packaging_concept: "Packaging Concept",
    image_prompt: "AI Photography Prompt"
};

function showResults(content) {

    const results = $("creativeResults");
    results.replaceChildren();

    for (const [key, title] of Object.entries(fields)) {

        const value = content[key];

        if (typeof value !== "string") continue;

        const card = document.createElement("article");
        card.className = "result-card";

        const heading = document.createElement("h3");
        heading.textContent = title;

        const text = document.createElement("p");
        text.textContent = value;

        const copy = document.createElement("button");
        copy.type = "button";
        copy.textContent = "Copy Content";

        copy.addEventListener("click", async () => {

            try {
                await navigator.clipboard.writeText(value);
                copy.textContent = "Copied";
            } catch {
                copy.textContent = "Copy unavailable";
            }
        });

        card.append(heading, text, copy);
        results.append(card);
    }
}

form.addEventListener("submit", async event => {

    event.preventDefault();

    const button = $("generateButton");

    if (button.disabled) return;

    button.disabled = true;

    $("status").textContent =
        "Generating professional creative content...";

    try {

        const payload = Object.fromEntries(new FormData(form));

        const csrf = document.querySelector(
            'meta[name="csrf-token"]'
        ).content;

        const response = await fetch(
            "/api/creative-studio/generate",
            {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrf
                },
                body: JSON.stringify(payload),
                signal: AbortSignal.timeout(65000)
            }
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(
                result.message || "Generation failed."
            );
        }

        showResults(result.content);

        $("posterHeadline").value = result.content.headline;
        $("posterSlogan").value = result.content.slogan;

        renderPoster();

        $("status").textContent =
            "Creative content generated successfully.";

    } catch (error) {

        $("status").textContent =
            error.name === "TimeoutError"
            ? "AI request timed out."
            : error.message || "AI generation unavailable.";

    } finally {

        button.disabled = false;
    }
});

$("sampleButton").addEventListener("click", () => {

    form.elements.business.value = "NovaSound";
    form.elements.product.value = "Premium Wireless Headphones";

    form.elements.description.value =
        "Premium matte black wireless over-ear headphones " +
        "with gold accents, an adjustable headband and " +
        "comfortable leather ear cushions.";

    form.elements.audience.value =
        "Music lovers and professionals";

    form.elements.style.value = "Luxury";

    $("posterHeadline").value = "Experience Premium Sound";
    $("posterSlogan").value = "Style meets comfort.";

    renderPoster();
});

function downloadPoster(format) {

    if (!photo) return;

    canvas.toBlob(blob => {

        if (!blob) {
            $("posterStatus").textContent = "Export failed.";
            return;
        }

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");

        link.href = url;
        link.download =
            "marketnova-poster." +
            (format === "image/png" ? "png" : "jpg");

        link.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);

    }, format, 0.95);
}

$("downloadPNG").addEventListener(
    "click", () => downloadPoster("image/png")
);

$("downloadJPG").addEventListener(
    "click", () => downloadPoster("image/jpeg")
);

[
    "posterHeadline",
    "posterSlogan",
    "backgroundColor",
    "accentColor",
    "resolution"
].forEach(id => {
    $(id).addEventListener("input", renderPoster);
});

form.elements.business.addEventListener("input", renderPoster);
form.elements.product.addEventListener("input", renderPoster);

window.addEventListener("beforeunload", () => {
    if (photoURL) URL.revokeObjectURL(photoURL);
});

renderPoster();


[
    "photoZoom",
    "photoX",
    "photoY",
    "photoBrightness",
    "photoContrast",
    "photoFit"
].forEach(id => {
    $(id).addEventListener("input", renderPoster);
});

$("posterTemplate").addEventListener("change", () => {

    const themes = {
        luxury: ["#101827", "#d4af37"],
        modern: ["#101827", "#67e8f9"],
        minimal: ["#ffffff", "#334155"],
        commercial: ["#102451", "#fbbf24"]
    };

    const colors = themes[$("posterTemplate").value];

    $("backgroundColor").value = colors[0];
    $("accentColor").value = colors[1];

    renderPoster();
});

$("resetPhoto").addEventListener("click", () => {

    $("photoZoom").value = "1";
    $("photoX").value = "0";
    $("photoY").value = "0";
    $("photoBrightness").value = "100";
    $("photoContrast").value = "100";
    $("photoFit").value = "contain";

    renderPoster();
});
