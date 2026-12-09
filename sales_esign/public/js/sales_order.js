frappe.ui.form.on("Sales Order", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || !frm.doc.agreement_status) return;

		sales_esign.set_headline(frm);
		sales_esign.add_buttons(frm);
	},
});

frappe.provide("sales_esign");

Object.assign(sales_esign, {
	HEADLINES: {
		Pending: ["Menunggu tanda tangan customer", "orange"],
		Viewed: ["Customer sudah membuka perjanjian, menunggu tanda tangan", "orange"],
		Rejected: ["Perjanjian ditolak customer", "red"],
		Expired: ["Link tanda tangan kedaluwarsa", "red"],
		Cancelled: ["Perjanjian dibatalkan", "gray"],
	},

	set_headline(frm) {
		const { agreement_status, payment_status } = frm.doc;
		let [message, color] = this.HEADLINES[agreement_status] || [];

		if (agreement_status === "Signed") {
			[message, color] = {
				"Link Sent": ["Perjanjian ditandatangani, menunggu pembayaran", "blue"],
				Paid: ["Lunas", "green"],
				Expired: ["Link pembayaran kedaluwarsa", "red"],
				Cancelled: ["Link pembayaran dibatalkan", "red"],
			}[payment_status] || ["Perjanjian ditandatangani", "blue"];
		}
		if (message) frm.dashboard.set_headline_alert(__(message), color);
	},

	add_buttons(frm) {
		const group = __("E-Sign");
		const { agreement_status, payment_status } = frm.doc;

		if (["Pending", "Viewed", "Expired"].includes(agreement_status)) {
			frm.add_custom_button(__("Resend Signing Link"), () => this.resend(frm, "resend_signing_link", 1), group);
			frm.add_custom_button(__("Copy Signing Link"), () => this.resend(frm, "resend_signing_link", 0), group);
		}

		if (agreement_status === "Signed" && ["Link Sent", "Expired", "Cancelled"].includes(payment_status)) {
			frm.add_custom_button(__("Resend Payment Link"), () => this.resend(frm, "resend_payment_link", 1), group);
			frm.add_custom_button(__("Copy Payment Link"), () => this.resend(frm, "resend_payment_link", 0), group);
		}

		frm.add_custom_button(
			__("View Activity Log"),
			() => frappe.set_route("List", "Order Activity Log", { sales_order: frm.doc.name }),
			group
		);
	},

	resend(frm, method, send_email) {
		const run = () =>
			frappe.call({
				method: `sales_esign.api.internal.${method}`,
				args: { sales_order: frm.doc.name, send_email },
				freeze: true,
				callback: (r) => {
					if (send_email) {
						frappe.show_alert({ message: __("Link dikirim ke {0}", [r.message.sent_to]), indicator: "green" });
					} else {
						frappe.utils.copy_to_clipboard(r.message.url);
					}
					frm.reload_doc();
				},
			});

		if (send_email) {
			run();
		} else {
			frappe.confirm(__("Link baru akan dibuat dan link lama tidak berlaku lagi. Lanjutkan?"), run);
		}
	},
});
