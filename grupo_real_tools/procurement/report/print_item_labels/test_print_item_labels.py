from unittest import TestCase
from unittest.mock import patch

import frappe

from . import print_item_labels as report


class TestPrintItemLabels(TestCase):
	def test_groups_variants_and_keeps_their_own_images(self):
		items = [
			frappe._dict(name="BLUE", item_name="Blue", item_group="Shirts", variant_of="SHIRT", image="/files/blue.jpg"),
			frappe._dict(name="BELT", item_name="Belt", item_group="Accessories", image="/files/belt.jpg"),
			frappe._dict(name="RED", item_name="Red", item_group="Shirts", variant_of="SHIRT", image="/files/red.jpg", stock_uom="Unit"),
		]
		templates = {"SHIRT": frappe._dict(name="SHIRT", item_name="Shirt")}
		price = {"formatted_mrp": "$20", "formatted_price": "$15", "discount_percent": 25}

		with patch.object(report, "get_catalog_item_price", return_value=price) as get_price:
			rows = report.build_tree(items, templates, {"BLUE": 2, "RED": 4, "BELT": 1})

		self.assertEqual([row["item_code"] for row in rows], ["SHIRT", "BLUE", "RED", "BELT"])
		self.assertEqual([row["indent"] for row in rows], [0, 1, 1, 0])
		self.assertTrue(rows[0]["is_template"])
		self.assertEqual(rows[1]["image"], "/files/blue.jpg")
		self.assertEqual(rows[2]["image"], "/files/red.jpg")
		self.assertEqual(rows[2]["qty"], 4)
		self.assertEqual(rows[2]["stock_uom"], "Unit")
		self.assertEqual(rows[2]["rate"], "$15")
		self.assertEqual([call.args[0] for call in get_price.call_args_list], ["BLUE", "BELT", "RED"])

	def test_blank_filters_do_not_query_the_catalog(self):
		with patch.object(report, "_", side_effect=str), patch.object(report, "get_rows") as get_rows:
			_, rows, _ = report.execute({"company": "Test Company", "item_name": "  "})

		self.assertEqual(rows, [])
		get_rows.assert_not_called()
