
/* =====================================================
   MARKETNOVA AI
   ADVANCED WEBSITE INTERACTION ENGINE
   VERSION 2.0
===================================================== */

"use strict";


/* =====================================================
   01. WEBSITE INITIALIZATION
===================================================== */

document.addEventListener("DOMContentLoaded", function () {

    console.info("MarketNova AI: Initializing platform");

    const modules = [

        initializeTheme,
        initializeDropdowns,
        initializeMobileNavigation,
        initializeHeader,
        initializeBackToTop,
        initializeNotifications,
        initializeNavigation,
        initializeCharts,
        initializeCounters,
        initializeScrollReveal,
        initializePricing,
        initializeFAQ,
        initializeResourceSearch

    ];

    modules.forEach(function (initialize) {

        try {

            initialize();

        } catch (error) {

            console.error(
                "MarketNova AI:",
                initialize.name,
                error
            );

        }

    });

    console.info("MarketNova AI: Initialization complete");

});


/* =====================================================
   02. DARK AND LIGHT MODE
===================================================== */

function initializeTheme() {

    const root = document.documentElement;

    const themeToggle = document.getElementById(
        "themeToggle"
    );

    const themeIcon = document.getElementById(
        "themeIcon"
    );

    let savedTheme = "dark";

    try {

        savedTheme =
            localStorage.getItem("marketnova-theme") || "dark";

    } catch (error) {

        console.warn("Theme storage is unavailable.");

    }

    if (savedTheme !== "light") {

        savedTheme = "dark";

    }

    function applyTheme(theme) {

        root.setAttribute("data-theme", theme);

        if (themeIcon) {

            themeIcon.className = theme === "dark"
                ? "fa-solid fa-sun"
                : "fa-solid fa-moon";

        }

        if (themeToggle) {

            themeToggle.setAttribute(
                "aria-label",
                theme === "dark"
                    ? "Switch to light mode"
                    : "Switch to dark mode"
            );

        }

        const themeColor = document.querySelector(
            'meta[name="theme-color"]'
        );

        if (themeColor) {

            themeColor.setAttribute(
                "content",
                theme === "dark"
                    ? "#060b18"
                    : "#f4f7ff"
            );

        }

        try {

            localStorage.setItem(
                "marketnova-theme",
                theme
            );

        } catch (error) {

            console.warn("Unable to save theme preference.");

        }

        updateChartTheme();

    }

    applyTheme(savedTheme);

    if (themeToggle) {

        themeToggle.addEventListener("click", function () {

            const currentTheme =
                root.getAttribute("data-theme");

            const nextTheme =
                currentTheme === "dark"
                    ? "light"
                    : "dark";

            applyTheme(nextTheme);

        });

    }

}


/* =====================================================
   03. ADVANCED DROPDOWN NAVIGATION
===================================================== */

function closeDropdowns(exceptButton = null) {

    document.querySelectorAll(".dropdown-toggle")
        .forEach(function (button) {

            if (button === exceptButton) {

                return;

            }

            const menuId =
                button.getAttribute("aria-controls");

            const menu =
                document.getElementById(menuId);

            button.setAttribute(
                "aria-expanded",
                "false"
            );

            if (menu) {

                menu.hidden = true;

            }

        });

}


function initializeDropdowns() {

    const dropdownButtons =
        document.querySelectorAll(".dropdown-toggle");

    dropdownButtons.forEach(function (button) {

        const menuId =
            button.getAttribute("aria-controls");

        const menu =
            document.getElementById(menuId);

        if (!menu) {

            return;

        }

        button.addEventListener("click", function () {

            const isOpen =
                button.getAttribute("aria-expanded") === "true";

            closeDropdowns();

            if (!isOpen) {

                menu.hidden = false;

                button.setAttribute(
                    "aria-expanded",
                    "true"
                );

            }

        });

        menu.querySelectorAll("a")
            .forEach(function (link) {

                link.addEventListener("click", function () {

                    closeDropdowns();

                });

            });

    });

    // Close menus when clicking outside.

    document.addEventListener("click", function (event) {

        if (!event.target.closest(".nav-dropdown")) {

            closeDropdowns();

        }

    });

    // Keyboard accessibility.

    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape") {

            const activeButton = document.querySelector(
                '.dropdown-toggle[aria-expanded="true"]'
            );

            closeDropdowns();

            if (activeButton) {

                activeButton.focus();

            }

        }

    });

}


/* =====================================================
   04. RESPONSIVE MOBILE NAVIGATION
===================================================== */

function initializeMobileNavigation() {

    const toggle = document.getElementById(
        "mobileMenuToggle"
    );

    const navigation = document.getElementById(
        "mainNavigation"
    );

    const icon = document.getElementById(
        "mobileMenuIcon"
    );

    if (!toggle || !navigation) {

        return;

    }

    function setMenu(open) {

        navigation.classList.toggle("open", open);

        toggle.setAttribute(
            "aria-expanded",
            String(open)
        );

        toggle.setAttribute(
            "aria-label",
            open
                ? "Close navigation menu"
                : "Open navigation menu"
        );

        if (icon) {

            icon.className = open
                ? "fa-solid fa-xmark"
                : "fa-solid fa-bars";

        }

        if (!open) {

            closeDropdowns();

        }

    }

    toggle.addEventListener("click", function () {

        const isOpen =
            navigation.classList.contains("open");

        setMenu(!isOpen);

    });

    navigation.querySelectorAll("a")
        .forEach(function (link) {

            link.addEventListener("click", function () {

                setMenu(false);

            });

        });

    document.addEventListener("click", function (event) {

        if (
            navigation.classList.contains("open") &&
            !navigation.contains(event.target) &&
            !toggle.contains(event.target)
        ) {

            setMenu(false);

        }

    });

    document.addEventListener("keydown", function (event) {

        if (
            event.key === "Escape" &&
            navigation.classList.contains("open") &&
            !navigation.querySelector(
                '.dropdown-toggle[aria-expanded="true"]'
            ) &&
            !event.target.closest(".dropdown-toggle")
        ) {

            setMenu(false);

            toggle.focus();

        }

    });

    const desktopMedia = window.matchMedia(
        "(min-width: 1101px)"
    );

    desktopMedia.addEventListener("change", function (event) {

        if (event.matches) {

            setMenu(false);

        }

    });

}


/* =====================================================
   05. DYNAMIC HEADER
===================================================== */

function initializeHeader() {

    const header = document.getElementById(
        "siteHeader"
    );

    if (!header) {

        return;

    }

    function updateHeader() {

        header.classList.toggle(
            "scrolled",
            window.scrollY > 20
        );

    }

    updateHeader();

    window.addEventListener(
        "scroll",
        updateHeader,
        { passive: true }
    );

}


/* =====================================================
   06. BACK TO TOP BUTTON
===================================================== */

function initializeBackToTop() {

    const button = document.getElementById(
        "backToTop"
    );

    if (!button) {

        return;

    }

    function updateVisibility() {

        button.hidden = window.scrollY < 450;

    }

    updateVisibility();

    window.addEventListener(
        "scroll",
        updateVisibility,
        { passive: true }
    );

    button.addEventListener("click", function () {

        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

        window.scrollTo({

            top: 0,

            behavior: reducedMotion
                ? "auto"
                : "smooth"

        });

    });

}


/* =====================================================
   07. NOTIFICATION DISMISSAL
===================================================== */

function initializeNotifications() {

    const notifications =
        document.querySelectorAll(".notification");

    notifications.forEach(function (notification) {

        const closeButton = notification.querySelector(
            ".notification-close"
        );

        if (closeButton) {

            closeButton.addEventListener("click", function () {

                notification.remove();

            });

        }

    });

}


/* =====================================================
   08. ACTIVE NAVIGATION
===================================================== */

function initializeNavigation() {

    const currentPath =
        window.location.pathname.replace(/\/+$/, "") || "/";

    const links = document.querySelectorAll(
        ".main-navigation > a, .nav-links a"
    );

    links.forEach(function (link) {

        const linkURL = new URL(
            link.href,
            window.location.origin
        );

        const linkPath =
            linkURL.pathname.replace(/\/+$/, "") || "/";

        const isActive =
            linkURL.origin === window.location.origin &&
            linkPath === currentPath &&
            !linkURL.hash;

        link.classList.toggle("active", isActive);

        if (isActive) {

            link.setAttribute("aria-current", "page");

        } else {

            link.removeAttribute("aria-current");

        }

    });

}


/* =====================================================
   09. CHART MANAGEMENT
===================================================== */

const marketNovaCharts = [];


function getChartColors() {

    const isLight =
        document.documentElement.getAttribute(
            "data-theme"
        ) === "light";

    return {

        text: isLight
            ? "#52647d"
            : "#9cabc2",

        grid: isLight
            ? "rgba(50, 80, 130, 0.10)"
            : "rgba(150, 180, 230, 0.08)",

        tooltip: isLight
            ? "#ffffff"
            : "#101b2e",

        tooltipText: isLight
            ? "#14213d"
            : "#f4f7ff"

    };

}


function updateChartTheme() {

    const colors = getChartColors();

    marketNovaCharts.forEach(function (chart) {

        if (chart.options.scales) {

            Object.values(chart.options.scales)
                .forEach(function (scale) {

                    if (scale.ticks) {

                        scale.ticks.color = colors.text;

                    }

                    if (scale.grid) {

                        scale.grid.color = colors.grid;

                    }

                });

        }

        const plugins = chart.options.plugins;

        if (plugins && plugins.legend) {

            plugins.legend.labels.color = colors.text;

        }

        if (plugins && plugins.tooltip) {

            plugins.tooltip.backgroundColor =
                colors.tooltip;

            plugins.tooltip.titleColor =
                colors.tooltipText;

            plugins.tooltip.bodyColor =
                colors.tooltipText;

        }

        chart.update("none");

    });

}


/* =====================================================
   10. MARKETING PERFORMANCE CHART
   Illustrative data only
===================================================== */

function initializeCharts() {

    const canvas = document.getElementById(
        "performanceChart"
    );

    if (!canvas) {

        return;

    }

    if (typeof Chart === "undefined") {

        console.warn("Chart.js is not available.");

        return;

    }

    const context = canvas.getContext("2d");

    if (!context) {

        return;

    }

    const colors = getChartColors();

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    const gradient = context.createLinearGradient(
        0, 0, 0, 260
    );

    gradient.addColorStop(
        0,
        "rgba(0, 217, 255, 0.25)"
    );

    gradient.addColorStop(
        1,
        "rgba(0, 217, 255, 0.01)"
    );

    const chart = new Chart(context, {

        type: "line",

        data: {

            labels: [

                "May 12",
                "May 15",
                "May 18",
                "May 21",
                "May 24",
                "May 27",
                "May 30",
                "Jun 2",
                "Jun 5",
                "Jun 8",
                "Jun 11"

            ],

            datasets: [

                {

                    label: "Revenue Index",

                    data: [
                        65, 85, 78, 110, 95,
                        145, 125, 160, 140, 185, 170
                    ],

                    borderColor: "#00d9ff",

                    backgroundColor: gradient,

                    borderWidth: 2.5,

                    tension: 0.4,

                    fill: true,

                    pointRadius: 0,

                    pointHoverRadius: 6,

                    pointHoverBackgroundColor: "#00d9ff"

                },

                {

                    label: "Conversion Index",

                    data: [
                        40, 55, 48, 75, 60,
                        95, 80, 115, 90, 130, 115
                    ],

                    borderColor: "#a855f7",

                    backgroundColor: "#a855f7",

                    borderWidth: 2.5,

                    tension: 0.4,

                    fill: false,

                    pointRadius: 0,

                    pointHoverRadius: 6

                },

                {

                    label: "Traffic Index",

                    data: [
                        25, 35, 28, 50, 40,
                        65, 55, 80, 65, 95, 85
                    ],

                    borderColor: "#00d6b4",

                    backgroundColor: "#00d6b4",

                    borderWidth: 2,

                    tension: 0.4,

                    fill: false,

                    pointRadius: 0,

                    pointHoverRadius: 6

                }

            ]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false,

            animation: {

                duration: reducedMotion ? 0 : 1800,

                easing: "easeOutQuart"

            },

            interaction: {

                mode: "index",

                intersect: false

            },

            plugins: {

                legend: {

                    display: true,

                    position: "bottom",

                    labels: {

                        color: colors.text,

                        usePointStyle: true,

                        padding: 15,

                        boxWidth: 8,

                        font: {

                            size: 10,

                            family: "Inter"

                        }

                    }

                },

                tooltip: {

                    backgroundColor: colors.tooltip,

                    titleColor: colors.tooltipText,

                    bodyColor: colors.tooltipText,

                    padding: 12,

                    cornerRadius: 10,

                    displayColors: true,

                    callbacks: {

                        footer: function () {

                            return "Illustrative demo data";

                        }

                    }

                }

            },

            scales: {

                x: {

                    grid: {

                        display: false,

                        color: colors.grid

                    },

                    ticks: {

                        color: colors.text,

                        maxTicksLimit: 6,

                        font: {

                            size: 10

                        }

                    }

                },

                y: {

                    beginAtZero: true,

                    grid: {

                        color: colors.grid

                    },

                    ticks: {

                        color: colors.text,

                        font: {

                            size: 10

                        }

                    },

                    title: {

                        display: true,

                        text: "Performance Index",

                        color: colors.text

                    }

                }

            }

        }

    });

    marketNovaCharts.push(chart);

}


/* =====================================================
   11. ANIMATED STATISTICS
===================================================== */

function initializeCounters() {

    const counters = document.querySelectorAll(
        "[data-counter], .stat-card h3"
    );

    if (!counters.length) {

        return;

    }

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    function animateCounter(element) {

        const originalText =
            element.textContent.trim();

        const match = originalText.match(
            /^([^\d-]*)(-?[\d,]+(?:\.\d+)?)(.*)$/
        );

        if (!match) {

            return;

        }

        const prefix = match[1];

        const numberText = match[2];

        const suffix = match[3];

        const target = Number(
            numberText.replace(/,/g, "")
        );

        if (!Number.isFinite(target)) {

            return;

        }

        if (reducedMotion) {

            return;

        }

        const decimalPlaces =
            numberText.includes(".")
                ? numberText.split(".")[1].length
                : 0;

        const duration = 1300;

        let startTime = null;

        function update(timestamp) {

            if (startTime === null) {

                startTime = timestamp;

            }

            const progress = Math.min(
                (timestamp - startTime) / duration,
                1
            );

            const easedProgress =
                1 - Math.pow(1 - progress, 3);

            const currentValue =
                target * easedProgress;

            const formattedValue =
                currentValue.toLocaleString("en-US", {

                    minimumFractionDigits: decimalPlaces,

                    maximumFractionDigits: decimalPlaces,

                    useGrouping: numberText.includes(",")

                });

            element.textContent =
                prefix + formattedValue + suffix;

            if (progress < 1) {

                requestAnimationFrame(update);

            } else {

                element.textContent = originalText;

            }

        }

        requestAnimationFrame(update);

    }

    if (!("IntersectionObserver" in window)) {

        return;

    }

    const observer = new IntersectionObserver(

        function (entries) {

            entries.forEach(function (entry) {

                if (entry.isIntersecting) {

                    animateCounter(entry.target);

                    observer.unobserve(entry.target);

                }

            });

        },

        {

            threshold: 0.2

        }

    );

    counters.forEach(function (counter) {

        observer.observe(counter);

    });

}


/* =====================================================
   12. SCROLL REVEAL ANIMATIONS
===================================================== */

function initializeScrollReveal() {

    const elements = document.querySelectorAll(
        ".reveal"
    );

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    if (
        reducedMotion ||
        !("IntersectionObserver" in window) ||
        !elements.length
    ) {

        return;

    }

    const observer = new IntersectionObserver(

        function (entries) {

            entries.forEach(function (entry) {

                if (entry.isIntersecting) {

                    entry.target.classList.add("visible");

                    observer.unobserve(entry.target);

                }

            });

        },

        {

            threshold: 0.1

        }

    );

    elements.forEach(function (element) {

        observer.observe(element);

    });

    document.documentElement.classList.add("js-ready");

}


/* =====================================================
   13. PRICING BILLING SWITCH
   Prepared for the upcoming pricing page
===================================================== */

function initializePricing() {

    const billingButtons =
        document.querySelectorAll("[data-billing]");

    const priceElements =
        document.querySelectorAll(
            "[data-monthly-price][data-yearly-price]"
        );

    if (!billingButtons.length || !priceElements.length) {

        return;

    }

    function updatePricing(period) {

        const yearly = period === "yearly";

        billingButtons.forEach(function (button) {

            const active =
                button.dataset.billing === period;

            button.classList.toggle("active", active);

            button.setAttribute(
                "aria-pressed",
                String(active)
            );

        });

        priceElements.forEach(function (element) {

            const price = Number(

                yearly
                    ? element.dataset.yearlyPrice
                    : element.dataset.monthlyPrice

            );

            if (!Number.isFinite(price) || price < 0) {

                return;

            }

            element.textContent =
                price.toLocaleString("en-US", {

                    style: "currency",

                    currency: "USD",

                    maximumFractionDigits: 2

                });

        });

        document.querySelectorAll("[data-billing-label]")
            .forEach(function (label) {

                label.textContent = yearly
                    ? "per month, billed annually"
                    : "per month, billed monthly";

            });

    }

    billingButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            if (
                button.dataset.billing === "monthly" ||
                button.dataset.billing === "yearly"
            ) {

                updatePricing(button.dataset.billing);

            }

        });

    });

    updatePricing("monthly");

}


/* =====================================================
   14. FAQ ACCORDION
===================================================== */

function initializeFAQ() {

    const questions =
        document.querySelectorAll(".faq-question");

    questions.forEach(function (question) {

        const answerId =
            question.getAttribute("aria-controls");

        const answer =
            document.getElementById(answerId);

        if (!answer) {

            return;

        }

        question.setAttribute("aria-expanded", "false");

        answer.hidden = true;

        question.addEventListener("click", function () {

            const isOpen =
                question.getAttribute("aria-expanded") === "true";

            question.setAttribute(
                "aria-expanded",
                String(!isOpen)
            );

            answer.hidden = isOpen;

        });

    });

}


/* =====================================================
   15. RESOURCE SEARCH AND CATEGORY FILTERS
===================================================== */

function initializeResourceSearch() {

    const searchInput = document.getElementById(
        "resourceSearch"
    );

    const cards = document.querySelectorAll(
        ".resource-card[data-category]"
    );

    const filters = document.querySelectorAll(
        "[data-resource-filter]"
    );

    const emptyState = document.getElementById(
        "resourceEmptyState"
    );

    if (!cards.length) {

        return;

    }

    let selectedCategory = "all";

    function filterResources() {

        const searchTerm = searchInput
            ? searchInput.value.trim().toLowerCase()
            : "";

        let visibleCount = 0;

        cards.forEach(function (card) {

            const category =
                card.dataset.category.toLowerCase();

            const content =
                card.textContent.toLowerCase();

            const matchesCategory =
                selectedCategory === "all" ||
                selectedCategory === category;

            const matchesSearch =
                content.includes(searchTerm);

            const visible =
                matchesCategory && matchesSearch;

            card.hidden = !visible;

            if (visible) {

                visibleCount++;

            }

        });

        if (emptyState) {

            emptyState.hidden = visibleCount !== 0;

        }

    }

    if (searchInput) {

        searchInput.addEventListener(
            "input",
            filterResources
        );

    }

    filters.forEach(function (filter) {

        filter.addEventListener("click", function () {

            selectedCategory =
                filter.dataset.resourceFilter.toLowerCase();

            filters.forEach(function (item) {

                const active = item === filter;

                item.classList.toggle("active", active);

                item.setAttribute(
                    "aria-pressed",
                    String(active)
                );

            });

            filterResources();

        });

    });

    filterResources();

}


/* =====================================================
   END OF MARKETNOVA AI INTERACTION ENGINE
===================================================== */
