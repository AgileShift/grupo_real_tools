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
				if (report._no_refresh) return;

				const filters = {};
				for (const field of ["warehouse", "pricing_rule", "purchase_receipt"]) {
					if (report.get_filter_value(field)) filters[field] = "";
				}
				if (Object.keys(filters).length) {
					report.set_filter_value(filters);
				} else {
					update_source_filters(report);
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
			fieldtype: "MultiSelectList",
			options: "Item",
			get_data: (text) => frappe.db.get_link_options("Item", text, {disabled: 0}, 20),
		},
		{fieldname: "item_name", label: __("Item Name"), fieldtype: "Data"},
		{fieldname: "item_group", label: __("Item Group"), fieldtype: "Link", options: "Item Group"},
		{
			fieldname: "pricing_rule",
			label: __("Pricing Rule"),
			fieldtype: "Link",
			options: "Pricing Rule",
			on_change: update_source_filters,
			get_query() {
				const company = frappe.query_report.get_filter_value("company");
				return {filters: {disable: 0, apply_on: "Item Code", selling: 1, company}};
			},
		},
		{
			fieldname: "purchase_receipt",
			label: __("Purchase Receipt"),
			fieldtype: "Link",
			options: "Purchase Receipt",
			on_change: update_source_filters,
			get_query() {
				const company = frappe.query_report.get_filter_value("company");
				return {filters: {docstatus: 1, is_return: 0, company}};
			},
		},
		{
			fieldname: "price_list",
			label: __("Price List"),
			fieldtype: "Link",
			options: "Price List",
			default: frappe.defaults.get_default("selling_price_list"),
			get_query: () => ({filters: {selling: 1, enabled: 1}}),
		},
		{
			fieldname: "print_format",
			label: __("Print Format"),
			fieldtype: "Link",
			options: "Print Format",
			get_query: () => ({filters: {doc_type: "Item", raw_printing: 1, disabled: 0}})
		},
	],
	get_datatable_options(options) {
		return {...options, cellHeight: 190, checkboxColumn: true, inlineFilters: true};
	},
	async onload(report) {
		update_source_filters(report, false);

		frappe.dom.set_style(
			`body[data-route="query-report/Print Item Labels"] .report-wrapper {
				.dt-header .dt-cell--filter,
				.dt-row-header .dt-cell--sticky-top {
					max-height: 100%;
				}
				.dt-scrollable .dt-row:has(.dt-tree-node__toggle) {
					--dt-cell-bg: var(--subtle-fg);
				}
				.dt-scrollable .dt-cell__content {
					align-content: center;
					white-space: normal;
					overflow-wrap: anywhere;
					text-overflow: clip;
				}
				.item-label-thumbnail {
					display: block;
					width: 100%;
					height: 100%;
					object-fit: contain;
				}
			}`,
			"print-item-labels-table-style"
		);

		report.page.add_inner_button(__("Print Labels"), () => {
			const items = report.datatable
				? report.get_checked_items().filter((item) => item?.item_code && !item.is_template)
				: [];
			if (!items.length) {
				frappe.msgprint(__("Select at least one item to print."));
				return;
			}

			const print_format = report.get_filter_value("print_format");
			if (!print_format) {
				frappe.msgprint(__("Select a Print Format."));
				return;
			}

			print_item_labels(items, {
				print_format,
				company: report.get_filter_value("company"),
				price_list: report.get_filter_value("price_list") || null,
			});
		});

		const company = report.get_filter_value("company");
		const warehouse = frappe.defaults.get_user_default("Warehouse");
		if (!company || !warehouse || report.get_filter_value("warehouse")) return;

		const matches = await frappe.db.get_list("Warehouse", {
			fields: ["name"],
			filters: {name: warehouse, company, is_group: 0},
			limit: 1,
		});
		if (matches.length) await report.get_filter("warehouse").set_value(warehouse);
	},
	formatter(value, row, column, data, default_formatter) {
		if (column.fieldname === "item_code" && value) {
			return frappe.model.can_read("Item") ? frappe.format(value, column, {label: value}) : frappe.utils.escape_html(value);
		}
		if (column.fieldname === "qty") {
			if (value == null) return "";
			const qty = frappe.format(value, column, {only_value: true});
			const uom = data?.stock_uom;
			return uom ? `${qty} ${frappe.utils.escape_html(__(uom))}` : qty;
		}
		if (column.fieldname === "rate" && value) {
			return `<strong class="text-success">${frappe.utils.escape_html(value)}</strong>`;
		}
		if (column.fieldname !== "image") {
			return default_formatter(value, row, column, data);
		}

		if (!data?.image) return "";

		const {origin} = window.location;
		const url = URL.parse(data.image, origin);
		if (!url || (url.origin !== origin && url.protocol !== "https:")) return "";

		const image = document.createElement("img");
		image.className = "item-label-thumbnail";
		image.src = url.href;
		image.alt = "";
		image.loading = "lazy";
		image.referrerPolicy = "no-referrer";
		return image.outerHTML;
	},
};

function update_source_filters(report, refresh = true) {
	const rule = report.get_filter("pricing_rule");
	const has_rule = Boolean(rule.get_value());
	const receipt = report.get_filter("purchase_receipt");
	const has_receipt = Boolean(receipt.get_value());

	rule.df.read_only = Number(has_receipt && !has_rule);
	receipt.df.read_only = Number(has_rule && !has_receipt);
	rule.refresh();
	receipt.refresh();

	if (refresh && !report._no_refresh) report.refresh(true);
}

async function print_item_labels(items, options) {
	try {
		const printer_map = JSON.parse(localStorage.getItem("print_format_printer_map") || "{}");
		const mapping = printer_map?.Item?.find((entry) => entry.print_format === options.print_format);
		if (!mapping?.printer) {
			frappe.msgprint(__("Set a printer for this format in the Item print view."));
			return;
		}

		const commands = [];
		for (const {item_code} of items) {
			const {message} = await frappe.call(
				"grupo_real_tools.procurement.report.print_item_labels.print_item_labels.render_item_label",
				{item_code, ...options}
			);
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
