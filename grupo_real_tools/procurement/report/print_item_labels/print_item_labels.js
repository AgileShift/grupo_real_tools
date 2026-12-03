frappe.query_reports["Print Item Labels"] = {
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
			default: 0,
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
	],
	get_datatable_options(options) {
		return {...options, cellHeight: 190, checkboxColumn: true};
	},
	after_datatable_render(datatable) {
		datatable.rowmanager.checkAll(false);
		const select_all = datatable.header.querySelector('.dt-cell--col-0 input[type="checkbox"]');
		if (select_all) select_all.checked = false;
		set_label_row_heights(datatable);

		datatable.bodyScrollable.addEventListener("change", update_template_selection);
		datatable.wrapper.addEventListener("click", toggle_label_row_selection);
	},
	async onload(report) {
		update_source_filters(report);

		frappe.dom.set_style(
			`body[data-route="query-report/Print Item Labels"] .report-wrapper {
				.dt-header .dt-cell--filter,
				.dt-row-header .dt-cell--sticky-top {
					max-height: 100%;
				}
				.dt-cell--col-0:has(input[type="checkbox"]),
				.dt-scrollable .dt-cell:has(.item-label-code) {
					cursor: pointer;
				}
				.dt-scrollable .dt-row:has(.dt-tree-node__toggle) {
					--dt-cell-bg: var(--subtle-fg);
				}
				.dt-scrollable .dt-row > .dt-cell {
					max-height: 100%;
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

		report.page.add_inner_button(__("Printer Settings"), () =>
			frappe.views.pageview.with_page("print", () => {
				if (!frappe.pages.print) new frappe.views.Page("print");

				const print_view = Object.create(frappe.ui.form.PrintView.prototype);
				print_view.frm = {doctype: "Item"};
				print_view.printer_setting_dialog();
			})
		);

		const print_labels = __("Print Labels");
		report.page.add_inner_button(print_labels, () => {
			const items = report.datatable ? report.get_checked_items().filter((item) => item?.item_code && !item.is_template) : [];

			if (!items.length) {
				frappe.msgprint(__("Select at least one Item"));
				return;
			}
			if (items.some(({label_pricing}) => !label_pricing)) {
				frappe.msgprint(__("Please refresh the report and try again."));
				return;
			}

			show_print_labels_dialog(items, report);
		});
		report.page.change_inner_button_type(print_labels, null, "primary");

		const company = report.get_filter_value("company");
		const warehouse = frappe.defaults.get_user_default("Warehouse");
		if (!company || !warehouse || report.get_filter_value("warehouse")) return;

		const {message} = await frappe.db.get_value("Warehouse", {name: warehouse, company, is_group: 0}, "name");
		if (message?.name) await report.get_filter("warehouse").set_value(warehouse);
	},
	formatter(value, row, column, data, default_formatter) {
		if (column.fieldname === "item_code" && value) {
			const code = frappe.model.can_read("Item")
				? frappe.format(value, column, {label: value})
				: frappe.utils.escape_html(value);
			return `<span class="item-label-code">${code}</span>`;
		}
		if (column.fieldname === "qty") {
			if (value == null) return "";
			const qty = frappe.format(value, column, {only_value: true});
			const uom = data?.stock_uom;
			return uom ? `${qty} ${frappe.utils.escape_html(__(uom))}` : qty;
		}
		if (column.fieldname === "discount_percentage") {
			return frappe.format(value || null, column, {only_value: true});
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

function toggle_label_row_selection(event) {
	const target = event.target;
	if (target.closest("a, input, .item-label-code, .dt-tree-node__toggle")) return;

	const cell = target.closest(".dt-cell");
	if (cell?.matches(".dt-cell--col-0")) {
		cell.querySelector('input[type="checkbox"]')?.click();
	} else if (cell?.querySelector(".item-label-code")) {
		cell.closest(".dt-row")?.querySelector('.dt-cell--col-0 input[type="checkbox"]')?.click();
	}
}

function update_template_selection(event) {
	const checkbox = event.target;
	if (!checkbox.matches(".dt-cell--col-0 input[type='checkbox']")) return;

	const row_index = Number(checkbox.closest(".dt-cell").dataset.rowIndex);
	const {datamanager, rowmanager} = frappe.query_report.datatable;
	const row = datamanager.getData(row_index);

	if (row?.is_template) {
		for (const child of datamanager.getImmediateChildren(row_index)) {
			rowmanager.checkRow(child, checkbox.checked);
		}
		return;
	}

	if (row?.indent !== 1) return;

	let parent_index = row_index - 1;
	while (datamanager.getData(parent_index)?.indent === 1) parent_index--;
	if (!datamanager.getData(parent_index)?.is_template) return;

	const checked_rows = new Set(rowmanager.getCheckedRows());
	const all_variants_checked = datamanager.getImmediateChildren(parent_index)
		.every((child) => checked_rows.has(String(child)));
	rowmanager.checkRow(parent_index, all_variants_checked);
}

function set_label_row_heights(datatable) {
	const {bodyRenderer, datamanager, rowmanager, bodyScrollable, options} = datatable;
	const list = bodyRenderer.hyperlist;
	if (!list || list.label_row_heights_enabled || !options.treeView) return;

	const refresh = list.refresh.bind(list);
	const row_positions = new Map();
	list.label_row_heights_enabled = true;

	// DataTable builds this list again when the visible row order changes.
	list.refresh = (container, config) => {
		const visible = new Set(bodyRenderer.visibleRowIndices);
		const ordered = datamanager.rowViewOrder.filter((index) => visible.has(index));
		const generate = config.generate;
		let top = 0;

		row_positions.clear();
		const heights = ordered.map((row_index) => {
			const height = datamanager.getData(row_index)?.is_template ? 35 : options.cellHeight;
			row_positions.set(row_index, {top, height});
			top += height;
			return height;
		});

		return refresh(container, {
			...config,
			itemHeight: heights,
			generate(index) {
				const row = generate(index);
				row.style.height = `${heights[index]}px`;
				return row;
			},
		});
	};

	rowmanager.scrollToRow = (row_index) => {
		const row = row_positions.get(Number(row_index));
		if (!row) return;

		const {scrollTop, clientHeight} = bodyScrollable;
		if (row.top < scrollTop) {
			bodyScrollable.scrollTop = row.top;
		} else if (row.top + row.height > scrollTop + clientHeight) {
			bodyScrollable.scrollTop = row.top + row.height - clientHeight;
		}
	};

	bodyRenderer.renderRows(bodyRenderer.visibleRows);
}

function update_source_filters(report) {
	const rule = report.get_filter("pricing_rule");
	const has_rule = Boolean(rule.get_value());
	const receipt = report.get_filter("purchase_receipt");
	const has_receipt = Boolean(receipt.get_value());

	rule.df.read_only = Number(has_receipt && !has_rule);
	receipt.df.read_only = Number(has_rule && !has_receipt);
	rule.refresh();
	receipt.refresh();

	if (!report._no_refresh) report.refresh(true);
}

function show_print_labels_dialog(items, report) {
	const warehouse = report.get_filter_value("warehouse");
	const dialog = new frappe.ui.Dialog({
		title: __("Print Labels"),
		fields: [
			{
				fieldname: "print_format",
				label: __("Print Format"),
				fieldtype: "Link",
				options: "Print Format",
				default: "Item Label With Price",
				reqd: 1,
				get_query: () => ({filters: {doc_type: "Item", raw_printing: 1, disabled: 0}}),
			},
			{fieldname: "print_negative", label: __("Negative"), fieldtype: "Check"},
			{
				fieldname: "quantity_mode",
				label: __("Quantity"),
				fieldtype: "Select",
				options: [
					{value: "one", label: __("One per Item")},
					{value: "stock", label: __("Available Qty"), disabled: !warehouse},
					{value: "fixed", label: __("Fixed Qty per Item")},
				],
				default: "one",
				reqd: 1,
			},
			{
				fieldname: "fixed_qty",
				label: __("Qty"),
				fieldtype: "Int",
				default: 1,
				depends_on: "eval:doc.quantity_mode === 'fixed'",
				mandatory_depends_on: "eval:doc.quantity_mode === 'fixed'",
			},
			{fieldname: "total_qty", label: __("Total Qty"), fieldtype: "Int", read_only: 1, default: items.length},
		],
		primary_action_label: __("Print"),
		primary_action(values) {
			const labels = items
				.map((item) => ({...item, copies: get_label_copies(item, values)}))
				.filter(({copies}) => copies > 0);
			if (!labels.length) {
				frappe.msgprint(values.quantity_mode === "fixed"
					? __("Quantity must be greater than zero")
					: __("No labels to print."));
				return;
			}

			dialog.hide();
			return print_item_labels(labels, {
				print_format: values.print_format,
				company: report.get_filter_value("company"),
				print_negative: Boolean(values.print_negative),
			});
		},
	});

	const update_total = () => {
		const values = dialog.get_values(true);
		dialog.set_value("total_qty", items.reduce((total, item) => total + get_label_copies(item, values), 0));
	};
	dialog.get_field("quantity_mode").df.onchange = update_total;
	dialog.get_field("fixed_qty").df.onchange = update_total;
	dialog.on_page_show = () => dialog.get_primary_btn().trigger("focus");
	dialog.show();
}

function get_label_copies(item, {quantity_mode, fixed_qty}) {
	if (quantity_mode === "stock") return Math.max(0, Math.floor(item.qty ?? 0));
	if (quantity_mode === "fixed") return Number.isSafeInteger(fixed_qty) && fixed_qty > 0 ? fixed_qty : 0;
	return 1;
}

async function print_item_labels(items, {print_format, company, print_negative}) {
	try {
		const printer_map = JSON.parse(localStorage.getItem("print_format_printer_map") || "{}");
		const printer = printer_map?.Item?.find((entry) => entry.print_format === print_format)?.printer;
		if (!printer) {
			frappe.msgprint({
				title: __("Printer mapping not set."),
				message: __("Please set a printer mapping for this print format in the Printer Settings"),
				indicator: "orange",
			});
			return;
		}

		const commands = [];
		for (const {item_code, label_pricing, copies} of items) {
			const item = await frappe.db.get_doc("Item", item_code);
			const label = await frappe.xcall("frappe.www.printview.get_rendered_raw_commands", {
				print_format,
				doc: {
					...item,
					label_options: {pricing: label_pricing, company_name: company, negative: print_negative},
				},
			});
			if (!label?.raw_commands) throw new Error(__("No print data for {0}.", [item_code]));
			commands.push(label.raw_commands.repeat(copies));
		}

		await frappe.ui.form.qz_connect();
		await qz.print(qz.configs.create(printer, {forceRaw: true}), commands);
		frappe.ui.form.qz_success();
	} catch (error) {
		if (error) frappe.ui.form.qz_fail(error);
	}
}
