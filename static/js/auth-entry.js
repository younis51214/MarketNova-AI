
(function () {
    "use strict";

    const form = document.getElementById("loginForm")
        || document.getElementById("registerForm");

    if (!form) return;

    const email = document.getElementById("email");
    const password = document.getElementById("password");
    const confirm = document.getElementById("confirmPassword");
    const human = document.getElementById("humanCheck");
    const hint = document.getElementById("mnHumanHint");
    const challenge = document.getElementById("mnChallenge");
    const image = document.getElementById("captchaImage");
    const frame = document.getElementById("mnCaptchaFrame");
    const loadingText = document.getElementById("mnCaptchaText");
    const refresh = document.getElementById("refreshCaptcha");
    const input = document.getElementById("captchaInput");
    const status = document.getElementById("captchaStatus");
    const submit = form.querySelector('button[type="submit"]');

    const fields = Array.from(
        form.querySelectorAll("[data-mn-entry]")
    );

    const originalSubmitHTML = submit.innerHTML;

    let state = "idle";
    let inFlight = false;
    let expiresAt = 0;
    let expiryTimer;
    let sequence = 0;

    function credentialsReady() {
        if (!email.value.trim() ||
            !email.validity.valid ||
            !password.value ||
            email.readOnly ||
            password.readOnly) {
            return false;
        }

        if (confirm) {
            const value = password.value;

            return value.length >= 12 &&
                /[A-Z]/.test(value) &&
                /[a-z]/.test(value) &&
                /[0-9]/.test(value) &&
                /[^A-Za-z0-9\s]/.test(value) &&
                new TextEncoder().encode(value).length <= 72 &&
                confirm.value === value &&
                !confirm.readOnly;
        }

        return true;
    }

    function updateSubmit() {
        submit.disabled = !(
            credentialsReady() &&
            human.checked &&
            state === "ready" &&
            Date.now() < expiresAt &&
            /^[A-Za-z0-9]{6}$/.test(input.value)
        );
    }

    function clearChallenge() {
        clearTimeout(expiryTimer);
        expiresAt = 0;
        input.value = "";
        input.disabled = true;
        challenge.hidden = true;
        state = "idle";
        status.textContent = "";
    }

    function updateGate() {
        const ready = credentialsReady();

        human.disabled = !ready;

        if (!ready) {
            human.checked = false;
            clearChallenge();

            hint.textContent =
                "Complete your email and password first.";
        } else {
            hint.textContent = human.checked
                ? "Complete the security challenge."
                : "Select I am human to continue.";
        }

        updateSubmit();
    }

    function setState(next) {
        state = next;
        frame.dataset.state = next;

        input.disabled = next !== "ready";
        refresh.disabled = next === "loading";

        frame.setAttribute(
            "aria-busy",
            String(next === "loading")
        );

        updateSubmit();
    }

    function loadCaptcha() {
        if (!human.checked || !credentialsReady()) return;

        challenge.hidden = false;

        setState("loading");
        loadingText.textContent = "Generating security challenge...";
        status.textContent = "";
        input.value = "";
        expiresAt = 0;

        clearTimeout(expiryTimer);

        if (inFlight) return;

        inFlight = true;

        const url = new URL(
            image.dataset.url,
            window.location.origin
        );

        url.searchParams.set(
            "fresh",
            Date.now() + "-" + (++sequence)
        );

        image.src = url.toString();
    }

    human.addEventListener("change", function () {
        if (human.checked && credentialsReady()) {
            loadCaptcha();
        } else {
            clearChallenge();
        }

        updateGate();
    });

    image.addEventListener("load", function () {
        inFlight = false;

        if (!human.checked || !credentialsReady()) {
            clearChallenge();
            return;
        }

        if (!image.naturalWidth) {
            setState("error");
            loadingText.textContent = "Unable to load CAPTCHA";
            return;
        }

        expiresAt = Date.now() + 180000;
        setState("ready");

        expiryTimer = setTimeout(function () {
            input.value = "";
            expiresAt = 0;
            setState("expired");
            loadingText.textContent = "Challenge expired";
            status.textContent = "Please refresh CAPTCHA.";
        }, 180000);
    });

    image.addEventListener("error", function () {
        inFlight = false;

        if (!human.checked) return;

        expiresAt = 0;
        setState("error");

        loadingText.textContent = "CAPTCHA unavailable";
        status.textContent = "Please select Refresh CAPTCHA.";
    });

    refresh.addEventListener("click", loadCaptcha);

    input.addEventListener("input", function () {
        input.value = input.value
            .replace(/[^A-Za-z0-9]/g, "")
            .slice(0, 6);

        updateSubmit();
    });

    function unlock(field) {
        if (field.readOnly) {
            field.value = "";
            field.readOnly = false;
        }

        updateGate();
    }

    fields.forEach(function (field) {
        field.addEventListener("focus", function () {
            unlock(field);
        });

        field.addEventListener("pointerdown", function () {
            unlock(field);
        });
    });

    function clearCredentials() {
        fields.forEach(function (field) {
            field.value = "";
            field.readOnly = true;

            field.dispatchEvent(new Event("input", {
                bubbles: true
            }));
        });

        const remember = document.getElementById("remember");
        const terms = document.getElementById("terms");

        if (remember) remember.checked = false;
        if (terms) terms.checked = false;
    }

    form.addEventListener("input", function (event) {
        if (event.target !== input) updateGate();
    });

    form.addEventListener("change", updateGate);
    form.addEventListener("focusout", updateGate);

    form.addEventListener("submit", function (event) {
        if (
            !credentialsReady() ||
            !human.checked ||
            state !== "ready" ||
            Date.now() >= expiresAt ||
            !/^[A-Za-z0-9]{6}$/.test(input.value)
        ) {
            event.preventDefault();
            event.stopImmediatePropagation();

            status.textContent =
                "Please complete the security verification.";

            return;
        }

        fields.forEach(function (field) {
            if (field.readOnly) {
                field.value = "";
                field.readOnly = false;
            }
        });

        if (!form.checkValidity()) {
            event.preventDefault();
            event.stopImmediatePropagation();
            form.reportValidity();
        }
    }, true);

    window.addEventListener("pageshow", function (event) {
        if (event.persisted) {
            submit.innerHTML = originalSubmitHTML;
            submit.disabled = false;

            human.checked = false;
            clearChallenge();
            clearCredentials();

            updateGate();
        }
    });

    if (form.dataset.mnFresh === "yes") {
        clearCredentials();
    }

    human.checked = false;
    clearChallenge();
    updateGate();

    // No CAPTCHA request is made until I am human is selected.
})();
