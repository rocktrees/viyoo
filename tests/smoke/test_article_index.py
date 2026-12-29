from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_article import article_index

HEADING = "Ångström & π"
LINES = [f"Section {i}. " + "Example wording 2.50 ± 0.05. " * 12 for i in range(3)]
TEXT = "\n\n".join([HEADING, *LINES])
BODY = "".join("<p>"+x+"</p>" for x in LINES)
ARTICLE = "<article><h1>Ångström &amp; π</h1>" + BODY + "</article>"


class ArticleTest(unittest.TestCase):
    def test_ordinary_ranges_and_optional_view(self):
        for source in (ARTICLE, '<form><input><main>'+ARTICLE+'</main></form>',
                       '<a><svg><svg></svg><svg></a>'+ARTICLE,
                       ARTICLE.replace("</p><p>", "<br>")):
            result = article_index(source, TEXT)
            self.assertEqual(TEXT[slice(*result["heading"])], HEADING)
            self.assertEqual([TEXT[slice(*r)] for r in result["paragraphs"]], LINES)

    def test_never_include_a_form_control_or_ambiguity(self):
        for html in (ARTICLE.replace("<p>", "<p hidden>"), ARTICLE.replace("article", "form"),
                     ARTICLE.replace("article", "nav"), ARTICLE.replace("<p>", "<p><button>x</button>"),
                     ARTICLE.replace("<p>", "<p aria-hidden=true>"), ARTICLE + "<h1>Another</h1>",
                     ARTICLE.replace("<p>", "<p style='display: none'>"),
                     ARTICLE.removesuffix("</article>"), ARTICLE.replace("<p>", "<p><input>"),
                     ARTICLE.replace(BODY, "<form>"+BODY+"</form>"), ARTICLE.replace("article", "template"),
                     ARTICLE.replace(BODY, "<article>"+BODY+"</article>")):
            self.assertIsNone(article_index(html, TEXT))
        for value in ("", TEXT + "\n"+HEADING, TEXT+"\n"+LINES[0],
                      TEXT.replace("2.50","2.51"), "\n".join([HEADING, *reversed(LINES)])):
            self.assertIsNone(article_index(ARTICLE, value))

    def test_image_metadata_has_no_evidence_offset(self):
        source = "<img alt='outside'>" + ARTICLE.replace("<p>", "<p><img alt='Only &amp; here'>", 1)
        result = article_index(source, TEXT)
        self.assertEqual(result["image_alternatives"], [{"image": 2, "alt": "Only & here"}])
        self.assertNotIn("Only", TEXT)

    def test_controls_banners_and_short_reviews(self):
        for source in ("<p>There are no reviews</p>", "<aside>"+BODY+"</aside>",
                       "<footer>"+BODY+"</footer>", BODY.split("</p>")[0]+"</p>"):
            self.assertIsNone(article_index(ARTICLE.replace(BODY, source), TEXT))
        self.assertIsNone(article_index("<div>"*140 + ARTICLE, TEXT))
        self.assertIsNone(article_index(ARTICLE, "x"*3_000_001))
