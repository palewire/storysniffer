"""Test the module."""

import pytest

from storysniffer import StorySniffer


@pytest.fixture(scope="module")
def sniffer() -> StorySniffer:
    return StorySniffer()


def test_guess(sniffer):
    func = sniffer.guess

    yes = "http://www.washingtonpost.com/investigations/us-intelligence-mining-data-from-nine-us-internet-companies-in-broad-secret-program/2013/06/06/3a0c0da8-cebf-11e2-8845-d970ccb04497_story.html"
    absolute_yes = "/investigations/us-intelligence-mining-data-from-nine-us-internet-companies-in-broad-secret-program/2013/06/06/3a0c0da8-cebf-11e2-8845-d970ccb04497_story.html"
    no = "http://www.cnn.com/"
    absolute_no = "/"
    busted = "foobar"

    assert func(yes)
    assert func(no) is not True
    assert func(absolute_yes)
    assert func(absolute_no) is not True
    assert func(busted) is not True
    assert func("http://www.facebook.com/foobar/") is not True
    assert func("http://careers.cnn.com/foobar/") is not True
    assert func("http://www.news.xxx/foobar/") is not True
    assert func("http://www.news.com/foobar.css") is not True
    assert func("http://www.news.com/foobar.jpg") is not True
    assert func("http://www.news.com/foobar.js") is not True
    assert func(
        "http://www.latimes.com/local/westside/la-me-lightning-strikes-20140728-story.html"
    )
    assert func("http://www.latimes.com/local/la-me-water-use-war-20140727-story.html")
    assert func("http://www.latimes.com/opinion/") is not True
    assert func("http://www.latimes.com/opinion/editorials/") is not True
    assert func("http://www.news.com/story/story.html")
    assert func(
        "http://www.cnn.com/video/data/2.0/video/us/2014/07/23/hln-husband-emails-sex-spreadsheet.hln.html?hpt=hp_t4"
    )


@pytest.mark.parametrize("url", ["", "   ", None])
def test_guess_empty(sniffer, url):
    assert sniffer.guess(url) is False


def test_guess_with_text(sniffer):
    url = "https://www.latimes.com/la-me-michael-jackson-dead26-2009jun26-story.html"
    assert sniffer.guess(url, text="King of Pop is dead at 50")


def test_tidy_text(sniffer):
    assert sniffer.tidy_text("  <b>King</b>\n of\tPop  ") == "king ofpop"


def test_models_are_packaged():
    paths = [
        StorySniffer.THIS_DIR / n
        for n in ("path-and-text-model.skops", "path-only-model.skops")
    ]
    assert all(p.is_file() for p in paths)


# Predictions recorded from the bundled models. If a dependency upgrade (scikit-learn,
# skops, pandas) changes what the models say, this test fails and flags it.
PATH_ONLY_EXPECTED = {
    "https://www.nytimes.com/2024/05/01/us/politics/trump-trial-testimony.html": True,
    "https://www.reuters.com/world/europe/ukraine-says-it-shot-down-drones-overnight-2024-05-01/": True,
    "https://www.latimes.com/california/story/2024-05-01/wildfire-evacuations": True,
    "https://www.nytimes.com/section/politics": False,
    "https://example.com/about/": False,
    "https://www.nbcnews.com/": False,
    "https://www.chicagotribune.com/tag/weather/": False,
    "https://www.cnn.com/login": False,
}

PATH_AND_TEXT_EXPECTED = [
    ("http://www.latimes.com/opinion/", "Wildfire forces thousands to evacuate", False),
    ("http://www.latimes.com/opinion/editorials/", "Read more", False),
    (
        "https://www.nytimes.com/2024/05/01/us/politics/trump-trial-testimony.html",
        "King of Pop is dead at 50",
        True,
    ),
    (
        "https://www.espn.com/nfl/story/_/id/39999999/draft-picks-grades",
        "Contact us",
        True,
    ),
    (
        "https://www.sfgate.com/bayarea/article/Bay-Area-storm-damage-19400000.php",
        "Home",
        False,
    ),
    (
        "https://www.nbcnews.com/",
        "Senate passes spending bill after late night vote",
        False,
    ),
    ("https://www.example.org/events/annual-gala", "Home", False),
    ("http://www.latimes.com/opinion/", "Contact us", False),
    ("http://www.latimes.com/opinion/editorials/", "Privacy policy", False),
    (
        "https://www.nytimes.com/2024/05/01/us/politics/trump-trial-testimony.html",
        "Wildfire forces thousands to evacuate",
        True,
    ),
]


@pytest.mark.parametrize(("url", "expected"), PATH_ONLY_EXPECTED.items())
def test_recorded_path_only_predictions(sniffer, url, expected):
    assert sniffer.guess(url) == expected


@pytest.mark.parametrize(("url", "text", "expected"), PATH_AND_TEXT_EXPECTED)
def test_recorded_path_and_text_predictions(sniffer, url, text, expected):
    assert sniffer.guess(url, text=text) == expected
