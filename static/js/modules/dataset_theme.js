
"use strict";

/* ==========================================
   MARKETNOVA AI
   THEME AND RESPONSIVE SIDEBAR SYSTEM
========================================== */

(function () {

    const THEME_KEY = "marketnova_dataset_theme";

    const root = document.documentElement;


    // ======================================
    // READ SAVED THEME
    // ======================================

    function getSavedTheme() {

        try {

            const saved = localStorage.getItem(
                THEME_KEY
            );

            if (
                saved === "dark" ||
                saved === "light"
            ) {

                return saved;

            }

        } catch (error) {

            console.warn(
                "Theme storage unavailable."
            );

        }

        return "dark";

    }


    // ======================================
    // APPLY THEME
    // ======================================

    function applyTheme(theme, save = true) {

        if (
            theme !== "dark" &&
            theme !== "light"
        ) {

            theme = "dark";

        }

        root.setAttribute(
            "data-theme",
            theme
        );

        const button = document.getElementById(
            "themeToggle"
        );

        if (button) {

            button.textContent = (
                theme === "dark"
                    ? "☀"
                    : "☾"
            );

            const description = (
                theme === "dark"
                    ? "Switch to light mode"
                    : "Switch to dark mode"
            );

            button.setAttribute(
                "aria-label",
                description
            );

            button.title = description;

        }

        if (save) {

            try {

                localStorage.setItem(
                    THEME_KEY,
                    theme
                );

            } catch (error) {

                console.warn(
                    "Unable to save theme preference."
                );

            }

        }

        document.dispatchEvent(

            new CustomEvent(
                "marketnova:themechange",
                {
                    detail: {
                        theme: theme
                    }
                }
            )

        );

    }


    // APPLY THEME BEFORE PAGE RENDERING

    applyTheme(
        getSavedTheme(),
        false
    );


    // ======================================
    // INITIALIZE WORKSPACE
    // ======================================

    function initializeWorkspace() {

        const themeButton =
            document.getElementById(
                "themeToggle"
            );

        const sidebarButton =
            document.getElementById(
                "sidebarToggle"
            );

        const sidebar =
            document.getElementById(
                "analyzerSidebar"
            );

        const mobileScreen =
            window.matchMedia(
                "(max-width: 900px)"
            );


        // THEME BUTTON

        if (themeButton) {

            themeButton.addEventListener(

                "click",

                function () {

                    const current =
                        root.getAttribute(
                            "data-theme"
                        );

                    const next = (
                        current === "dark"
                            ? "light"
                            : "dark"
                    );

                    applyTheme(next);

                }

            );

        }

        applyTheme(
            getSavedTheme(),
            false
        );


        // CREATE SIDEBAR OVERLAY

        const overlay =
            document.createElement("div");

        overlay.className =
            "sidebar-overlay";

        overlay.setAttribute(
            "aria-hidden",
            "true"
        );

        document.body.appendChild(
            overlay
        );


        // SIDEBAR ACCESSIBILITY

        if (sidebarButton) {

            sidebarButton.setAttribute(
                "aria-controls",
                "analyzerSidebar"
            );

            sidebarButton.setAttribute(
                "aria-expanded",
                "false"
            );

        }


        // OPEN SIDEBAR

        function openSidebar() {

            if (!mobileScreen.matches) {

                return;

            }

            document.body.classList.add(
                "sidebar-open"
            );

            if (sidebarButton) {

                sidebarButton.setAttribute(
                    "aria-expanded",
                    "true"
                );

            }

        }


        // CLOSE SIDEBAR

        function closeSidebar(
            restoreFocus = false
        ) {

            document.body.classList.remove(
                "sidebar-open"
            );

            if (sidebarButton) {

                sidebarButton.setAttribute(
                    "aria-expanded",
                    "false"
                );

                if (
                    restoreFocus &&
                    mobileScreen.matches
                ) {

                    sidebarButton.focus();

                }

            }

        }


        // TOGGLE SIDEBAR

        if (sidebarButton) {

            sidebarButton.addEventListener(

                "click",

                function () {

                    if (
                        document.body.classList.contains(
                            "sidebar-open"
                        )
                    ) {

                        closeSidebar();

                    } else {

                        openSidebar();

                    }

                }

            );

        }


        // CLOSE WHEN CLICKING OUTSIDE

        overlay.addEventListener(

            "click",

            function () {

                closeSidebar(true);

            }

        );


        // CLOSE WITH ESCAPE KEY

        document.addEventListener(

            "keydown",

            function (event) {

                if (

                    event.key === "Escape" &&

                    document.body.classList.contains(
                        "sidebar-open"
                    )

                ) {

                    closeSidebar(true);

                }

            }

        );


        // CLOSE AFTER NAVIGATION

        if (sidebar) {

            sidebar.querySelectorAll(

                ".navigation-link"

            ).forEach(function (link) {

                link.addEventListener(

                    "click",

                    function () {

                        if (mobileScreen.matches) {

                            closeSidebar();

                        }

                    }

                );

            });

        }


        // RESET SIDEBAR ON SCREEN RESIZE

        mobileScreen.addEventListener(

            "change",

            function (event) {

                if (!event.matches) {

                    closeSidebar();

                }

            }

        );

    }


    // ======================================
    // INITIALIZE AFTER HTML LOADS
    // ======================================

    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initializeWorkspace,

            {
                once: true
            }

        );

    } else {

        initializeWorkspace();

    }

})();
