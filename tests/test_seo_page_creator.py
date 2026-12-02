import unittest
from hub.seo_page_creator import render_draft, slugify, validate_page


def sample():
    return {
        "title": "Creative Art Activities for Children | Little Creative Minds",
        "description": "Explore creative arts and crafts learning ideas from Little Creative Minds for families who enjoy hands-on creative experiences.",
        "h1": "Creative Arts and Crafts for Children",
        "intro": "Creative experiences can give children and families enjoyable ways to explore ideas, materials, and imagination together.",
        "sections": [
            {"heading": "Make room for creativity", "paragraphs": ["Families can explore simple creative activities together using materials they already have at home."]},
            {"heading": "Explore different materials", "paragraphs": ["Paper, color, texture, and everyday craft supplies can become starting points for open-ended creative projects."]},
            {"heading": "Find your next creative idea", "paragraphs": ["Little Creative Minds shares creative arts and crafts learning experiences, including in-person activities and mailed art-kit offerings."]},
        ],
        "faqs": [],
        "review_notes": ["Confirm current program details before publication."],
    }


class SEOPageCreatorTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Kids Art & Craft Ideas"), "kids-art-craft-ideas")

    def test_invalid_slug(self):
        with self.assertRaises(ValueError):
            slugify("!!")

    def test_valid_page(self):
        self.assertEqual(len(validate_page(sample())["sections"]), 3)

    def test_rejects_extra_fields(self):
        page = sample()
        page["publish_now"] = True
        with self.assertRaises(ValueError):
            validate_page(page)

    def test_rejects_html_and_urls(self):
        page = sample()
        page["intro"] = "<script>alert(1)</script>"
        with self.assertRaises(ValueError):
            validate_page(page)

    def test_requires_three_sections(self):
        page = sample()
        page["sections"] = page["sections"][:2]
        with self.assertRaises(ValueError):
            validate_page(page)

    def test_draft_is_noindex_and_not_publishable(self):
        page = render_draft(sample(), "creative arts")
        self.assertIn('content="noindex, nofollow"', page)
        self.assertIn("PRIVATE SEO DRAFT", page)
        self.assertIn("Required human review", page)
        self.assertNotIn("<script", page.lower())


if __name__ == "__main__":
    unittest.main()
