frappe.query_reports["Print Item Labels"] = {
	tree: true,
	filters: [
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
			get_query: () => ({ filters: { is_group: 0 } }),
		},
		{ fieldname: "item_search", label: __("Item Code or Name"), fieldtype: "Data" },
	],
	get_datatable_options(options) {
		return { ...options, cellHeight: 60, checkboxColumn: true };
	},
	formatter(value, row, column, data, default_formatter) {
		if (column.fieldname !== "image") {
			return default_formatter(value, row, column, data);
		}
		if (!data?.image) return "";

		const url = URL.parse(data.image, window.location.origin);
		if (!url || (url.origin !== window.location.origin && url.protocol !== "https:")) return "";

		const image = document.createElement("img");
		image.src = url.href;
		image.alt = data.item_name;
		image.width = 48;
		image.height = 48;
		image.style.objectFit = "contain";
		image.loading = "lazy";
		image.referrerPolicy = "no-referrer";
		return image.outerHTML;
	},
	onload(report) {
		report.page.add_inner_button(__("Print Labels"), () => {
			const items = report.datatable
				? report.get_checked_items().filter((item) => item?.item_code && !item.is_template)
				: [];
			if (!items.length) {
				frappe.msgprint(__("Select at least one item to print."));
				return;
			}

			frappe.prompt(
				{
					fieldname: "print_format",
					label: __("Print Format"),
					fieldtype: "Link",
					options: "Print Format",
					reqd: 1,
					get_query: () => ({ filters: { doc_type: "Item", raw_printing: 1, disabled: 0 } }),
				},
				({ print_format }) => print_item_labels(items, print_format),
				__("Print Labels"),
				__("Print")
			);
		});
	},
};

async function print_item_labels(items, print_format) {
	try {
		const printer_map = JSON.parse(localStorage.getItem("print_format_printer_map") || "{}");
		const mapping = printer_map?.Item?.find((entry) => entry.print_format === print_format);
		if (!mapping?.printer) {
			frappe.msgprint(__("Set a printer for this format in the Item print view."));
			return;
		}

		const commands = [];
		for (const { item_code } of items) {
			const { message } = await frappe.call("frappe.www.printview.get_rendered_raw_commands", {
				doc: "Item",
				name: item_code,
				print_format,
			});
			if (!message?.raw_commands) throw new Error(__("No print data for {0}.", [item_code]));
			commands.push(message.raw_commands);
		}

		await frappe.ui.form.qz_connect();
		await qz.print(qz.configs.create(mapping.printer), commands);
		frappe.ui.form.qz_success();
	} catch (error) {
		frappe.ui.form.qz_fail(error);
	}
}
