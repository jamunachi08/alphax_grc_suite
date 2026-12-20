frappe.ui.form.on("GRC Identity Settings", {
	refresh(frm) {
		const s = (frm.doc.__onload || {}).status || {};
		const ok = s.covered;
		frm.get_field("status_html").$wrapper.html(`<div class="small" style="padding:10px 12px;border-radius:8px;background:var(--${ok ? "green" : "orange"}-50, var(--subtle-fg))">
			<b>${ok ? __("Two-factor sign-in is enforced for every GRC role.") : __("Two-factor sign-in is not enforced for every GRC role yet.")}</b>
			<div>${__("GRC users: {0}. Roles enforced: {1} of {2}. Single sign-on: {3}.", [s.grc_users || 0, (s.roles_enforced || []).length, (s.roles || []).length,
				(s.sso_providers || []).join(", ") || __("not set up")])}</div></div>`);
		const url = (frm.doc.__onload || {}).redirect_url;
		frm.get_field("redirect_url_html").$wrapper.html(url ? `<div class="small text-muted">${__("Redirect URL to register with the provider")}:<br><code>${frappe.utils.escape_html(url)}</code></div>` : "");
		const base = window.location.origin + "/api/method/alphax_grc_suite.sso.saml.";
		frm.get_field("saml_urls_html").$wrapper.html(`<div class="small text-muted">${__("Give these to your identity provider")}:<br>
			${__("Sign-in link")}: <code>${base}login</code><br>${__("Assertion consumer service")}: <code>${base}acs</code><br>
			${__("Metadata")}: <a href="${base}metadata" target="_blank"><code>${base}metadata</code></a></div>`);
		frm.add_custom_button(__("Apply Policy"), () => frm.call({ method: "apply", doc: frm.doc, freeze: true }).then(() => frm.reload_doc())).addClass("btn-primary");
	},
});
