import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler


def configure_logging(app):

    if app.extensions.get("marketnova_logging"):
        return

    # MARKETNOVA_VERCEL_LOGGING_V1
    import os

    if os.getenv("VERCEL") == "1":
        app.logger.setLevel(logging.INFO)
        app.extensions["marketnova_logging"] = True
        app.logger.info("MarketNova AI cloud logging initialized.")
        return

    directory = Path(
        app.instance_path
    ) / "logs"

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    formatter = logging.Formatter(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    )

    application_handler = RotatingFileHandler(

        directory / "application.log",

        maxBytes=5 * 1024 * 1024,

        backupCount=5,

        encoding="utf-8"

    )

    application_handler.setLevel(logging.INFO)
    application_handler.setFormatter(formatter)

    error_handler = RotatingFileHandler(

        directory / "errors.log",

        maxBytes=5 * 1024 * 1024,

        backupCount=5,

        encoding="utf-8"

    )

    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)

    app.logger.setLevel(logging.INFO)

    app.logger.addHandler(application_handler)
    app.logger.addHandler(error_handler)

    app.extensions["marketnova_logging"] = True

    app.logger.info(
        "MarketNova AI logging initialized."
    )