// TODO: Work in Progress!
frappe.ui.form.on("Payment Entry", {

	setup(frm) {
		if (frm.fields_dict.custom_payment_mode_picker) return;

		frappe.db.get_list('Mode of Payment', {
			filters: {'enabled': true}
		}).then((mode_of_payments) => {

			frappe.ui.form.make_control({
				parent: frm.fields_dict['mode_of_payment'].parent,
				df: {
					...frm.fields_dict['mode_of_payment'].df,
					...{
						fieldtype: 'MultiCheckSingle', columns: 3,
						options: mode_of_payments.map(c => c.name),
						on_change: (selected) => frm.set_value('mode_of_payment', selected)
					}
				},
				render_input: true,
			});

		});
	},

	async refresh(frm) {
		if (!frm.fields_dict.custom_payment_mode_picker) return;

		frm.payment_mode_options ??= await frappe.db.get_list("Mode of Payment", {
			fields: ["name"],
			filters: { enabled: 1 },
			order_by: "name asc",
			limit: 0,
		});
		render_payment_mode_picker(frm);
	},

	mode_of_payment(frm) {
		render_payment_mode_picker(frm);
	},

	posting_date(frm) {
		return frm.set_value("reference_date", frm.doc.posting_date);
	}

});

function render_payment_mode_picker(frm) {
	const picker = frm.fields_dict.custom_payment_mode_picker;
	if (!picker || !frm.payment_mode_options) return;

	const $wrapper = $(picker.wrapper).empty();
	const mode_field = frm.fields_dict.mode_of_payment;
	if (mode_field.get_status() !== "Write") return;

	const $grid = $("<div>").css({
		display: "grid",
		gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 13rem), 1fr))",
		gap: "0.5rem",
	}).appendTo($wrapper);

	for (const { name } of frm.payment_mode_options) {
		const selected = frm.doc.mode_of_payment === name;

		$("<button>", {
			type: "button",
			class: `btn btn-sm ${selected ? "btn-primary" : "btn-default"}`,
			"aria-pressed": String(selected),
		})
			.css({ textAlign: "left", whiteSpace: "normal" })
			.text(selected ? `✓ ${name}` : name)
			.on("click", () => frm.set_value("mode_of_payment", selected ? null : name))
			.appendTo($grid);
	}
}
