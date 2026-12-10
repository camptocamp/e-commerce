# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import html

from odoo.fields import Command
from odoo.tests import HttpCase, tagged

# A 1x1 white PNG
PNG = (
    b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4//8/AAX+Av4N70a4"
    b"AAAAAElFTkSuQmCC"
)


@tagged("post_install", "-at_install")
class TestAttributeDisplayType(HttpCase):
    """The specifications show values as their attribute is displayed."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        attribute_model = cls.env["product.attribute"]
        cls.finish = attribute_model.create(
            {
                "name": "Finish",
                "display_type": "color",
                "create_variant": "no_variant",
                "value_ids": [
                    Command.create({"name": "Red", "html_color": "#FF0000"}),
                    Command.create({"name": "Linen", "image": PNG}),
                    Command.create({"name": "Plain"}),
                ],
            }
        )
        cls.certification = attribute_model.create(
            {
                "name": "Certification",
                "display_type": "image",
                "create_variant": "no_variant",
                "value_ids": [
                    Command.create({"name": "ISO 9001", "image": PNG}),
                    Command.create({"name": "RoHS"}),
                ],
            }
        )
        cls.hazard = attribute_model.create(
            {
                "name": "Hazard",
                "display_type": "image",
                "create_variant": "no_variant",
                "value_ids": [Command.create({"name": "Danger", "image": PNG})],
            }
        )
        cls.template = cls.env["product.template"].create(
            {
                "name": "Solvent",
                "is_published": True,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [Command.set(attribute.value_ids.ids)],
                        }
                    )
                    for attribute in (cls.finish, cls.certification, cls.hazard)
                ],
            }
        )

    def _assert_values_displayed(self, section):
        """Check the values of the attributes in this part of a page.

        - Red is a swatch of its color, Linen a swatch of its image.
        - ISO 9001 and Danger (alone on its line) are images.
        - Plain and RoHS, with neither color nor image, keep their name.
        - Every swatch and image shows its value name on hover.
        """
        swatches = {
            swatch.get("title"): swatch.get("style")
            for swatch in section.xpath(".//*[hasclass('css_attribute_color')]")
        }
        self.assertEqual(swatches["Red"], "background: #FF0000")
        self.assertIn("/web/image/", swatches["Linen"])
        images = section.xpath(".//img[hasclass('o_wsale_attribute_value_image')]")
        self.assertEqual(
            {image.get("title") for image in images}, {"ISO 9001", "Danger"}
        )
        self.assertNotIn("Plain", swatches)
        text = section.text_content()
        self.assertIn("Plain", text)
        self.assertIn("RoHS", text)
        self.assertNotIn("Red", text)
        self.assertNotIn("ISO 9001", text)

    def test_product_page(self):
        """The product page shows the values as their attribute is displayed."""
        page = html.fromstring(self.url_open(self.template.website_url).text)
        self._assert_values_displayed(page.xpath("//*[@id='product_full_spec']")[0])

    def test_comparison_page(self):
        """The comparison page shows the values as their attribute is displayed."""
        response = self.url_open(
            f"/shop/compare?products={self.template.product_variant_id.id}"
        )
        page = html.fromstring(response.text)
        self._assert_values_displayed(page.xpath("//*[@id='o_comparelist_table']")[0])
