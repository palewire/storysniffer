"""Inspect a URL and estimate if it links to news story."""

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlparse

import pandas as pd
import skops.io
import tldextract

if TYPE_CHECKING:
    from sklearn.pipeline import Pipeline


class StorySniffer:
    """Inspect a URL and estimate if it links to news story."""

    THIS_DIR = Path(__file__).parent.absolute()

    # A list of URL parts that probably won't link to new stories
    DOMAIN_BLACKLIST = (
        "google",
        "twitter",
        "facebook",
        "doubleclick",
        "eventbrite",
        "youtube",
        "vimeo",
        "instagram",
        "ceros",
        "legacy",
        "pinterest",
    )

    SUBDOMAIN_BLACKLIST = (
        "careers",
        "mail",
        "account",
        "events",
        "help",
    )

    PATH_BLACKLIST = (
        "",
        "/",
        "/privacy/",
        "/about/",
    )

    EXT_BLACKLIST = (
        ".js",
        ".css",
        ".jpg",
        ".gif",
        ".png",
        ".pdf",
        ".xml",
        ".svg",
        ".ico",
        ".json",
    )

    # A list of URL parts we think will link to stories
    PATHPART_WHITELIST = (
        "/story",
        "/stories",
        "/article",
        "/feature",
        "/featured",
        "/blog",
        "/interactive",
        "/graphic",
        "/video",
        "/post",
        "/projects",
    )

    # A list of url parts that we are sure don't link to stories
    PATHPART_BLACKLIST = (
        "/sponsored/",
        "/sponsored-content/",
        "/tag/",
        "/category/",
        "/topics/",
        "/section/",
        "/search/",
        "/posterboard-ads/",
        "/classifieds/",
        "/marketplace/",
        "/deals/",
        "/coupons/",
        "/promotions/",
        "/shopping//wp-admin",
        "/wp-content",
        "/wp-includes",
        "/api/",
    )

    def __init__(self) -> None:
        """Initialize a new sniffer.

        Loads the two machine-learning models that ship with the package.

        Examples:
            >>> sniffer = StorySniffer()
            >>> sniffer.path_only_model is not None
            True
        """
        self.path_and_text_model = self.open_model("path-and-text-model.skops")
        self.path_only_model = self.open_model("path-only-model.skops")

    def open_model(self, path: str) -> "Pipeline":
        """Open the provided model.

        Args:
            path: The file name of a model stored next to this module.

        Returns:
            The fitted scikit-learn pipeline loaded from the file.

        Examples:
            >>> sniffer = StorySniffer()
            >>> model = sniffer.open_model("path-only-model.skops")
            >>> hasattr(model, "predict")
            True
        """
        model_path = self.THIS_DIR / path
        model: Pipeline = skops.io.load(
            model_path, trusted=skops.io.get_untrusted_types(file=model_path)
        )
        return model

    def tidy_text(self, t: str) -> str:
        """Clean up the provided text string.

        Args:
            t: Text from a page, such as a title or link label.

        Returns:
            The text lowercased, stripped of HTML tags and extra whitespace.

        Examples:
            >>> StorySniffer.tidy_text(None, "  <b>King of Pop</b> is  dead ")
            'king of pop is dead'
        """
        t = t.strip()
        t = t.replace("\n", "")
        t = t.replace("\t", "")
        t = t.lower()
        t = re.sub("<[^<]+?>", "", t)
        return " ".join(t.split())

    def guess(self, url: str, text: str | None = None) -> bool:
        """Estimate if the provided URL links to a news story.

        Args:
            url: The URL to inspect. A bare path like "/story/a-b.html" also works.
            text: Optional text that goes with the link, like a title or link label.

        Returns:
            True if the URL probably links to a news story, otherwise False.

        Examples:
            >>> sniffer = StorySniffer()
            >>> sniffer.guess("http://www.cnn.com/")
            False
            >>> sniffer.guess("")
            False
        """
        # Drop any nulls
        if not url or pd.isnull(url) or not url.strip():
            return False

        # Pull out the data we need
        urlparts = urlparse(url)
        path = urlparts.path
        tld = tldextract.extract(url)

        # Drop anything we're certain isn't a story
        if (
            tld.domain in self.DOMAIN_BLACKLIST
            or tld.subdomain in self.SUBDOMAIN_BLACKLIST
            or path in self.PATH_BLACKLIST
            or os.path.splitext(path)[1] in self.EXT_BLACKLIST
        ):
            return False

        # Pick which model we're using, based on the input
        if text:
            text = self.tidy_text(text)
            model = self.path_and_text_model
        else:
            model = self.path_only_model

        # Run a prediction
        data = pd.DataFrame([{"path": path, "text": text}])
        prediction: bool = model.predict(data)[0] == 1

        # If it's False but it has one of our whitelisted slugs, overturn the decision
        if (
            not prediction
            and path.startswith(self.PATHPART_WHITELIST)
            and len(path) > 10
            and ("-" in path or path.endswith(".html"))
        ):
            return True

        # If it's True but it starts with a bad prefix knock it out
        if prediction and path.startswith(self.PATHPART_BLACKLIST):
            return False

        # Return the result
        return prediction
