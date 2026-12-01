frappe.query_reports["Print Item Labels"] = {
	tree: true,
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			reqd: 1,
			default: frappe.defaults.get_default("company"),
			on_change(report) {
				if (report.get_filter_value("warehouse")) {
					report.set_filter_value("warehouse", "");
				} else {
					report.refresh(true);
				}
			},
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
			get_query() {
				const company = frappe.query_report.get_filter_value("company");
				return {filters: company ? {company, is_group: 0} : {name: ""}};
			},
		},
		{
			fieldname: "include_zero_stock_items",
			label: __("Include Zero Stock Items"),
			fieldtype: "Check",
		},
		{
			fieldname: "item_code",
			label: __("Item Code"),
			fieldtype: "Link",
			options: "Item",
			get_query: () => ({filters: {disabled: 0}}),
		},
		{fieldname: "item_name", label: __("Item Name"), fieldtype: "Data"},
		{fieldname: "item_group", label: __("Item Group"), fieldtype: "Link", options: "Item Group"},

	],
	get_datatable_options(options) {
		return {...options, checkboxColumn: true, inlineFilters: true};
	},
	formatter(value, row, column, data, default_formatter) {
		if (column.fieldname === "item_code" && value) {
			return frappe.model.can_read("Item")
				? frappe.format(value, column, {label: value})
				: frappe.utils.escape_html(value);
		}
		if (column.fieldname === "actual_qty") {
			return value == null ? "" : frappe.format(value, column);
		}
		if (column.fieldname !== "image") {
			return default_formatter(value, row, column, data);
		}
		if (!data?.image) return "";

		const url = URL.parse(data.image, window.location.origin);
		if (!url || (url.origin !== window.location.origin && url.protocol !== "https:")) return "";

		const image = document.createElement("img");
		image.src = url.href;
		image.alt = "";
		image.width = 24;
		image.height = 24;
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
					get_query: () => ({filters: {doc_type: "Item", raw_printing: 1, disabled: 0}}),
				},
				({print_format}) => print_item_labels(items, print_format),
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
		for (const {item_code} of items) {
			const {message} = await frappe.call("frappe.www.printview.get_rendered_raw_commands", {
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
