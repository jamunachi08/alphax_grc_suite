// AlphaX GRC v1.3.0 — Client Profile form controller
// When country or sector changes, suggest the matching framework list.

frappe.ui.form.on('GRC Client Profile', {
    country: function(frm) { suggest_frameworks(frm); },
    sector:  function(frm) { suggest_frameworks(frm); },
});

function suggest_frameworks(frm) {
    if (!frm.doc.country || !frm.doc.sector) return;
    if (frm.doc.applicable_frameworks &&
        frm.doc.applicable_frameworks.trim().length > 0) {
        // Don't overwrite an existing override silently
        return;
    }
    frappe.call({
        method: 'alphax_grc_suite.grc_consulting.doctype.grc_client_profile.grc_client_profile.get_suggested_frameworks',
        args: { country: frm.doc.country, sector: frm.doc.sector },
        callback: (r) => {
            if (r && r.message && r.message.length) {
                frm.set_value('applicable_frameworks', r.message.join('\n'));
            }
        },
    });
}

// v2.5: consulting actions for this client
frappe.ui.form.on('GRC Client Profile', {
    refresh(frm) {
        if (frm.is_new()) return;
        const G = __('Client actions');
        frm.add_custom_button(__('Adopt policy library'), () => {
            const d = new frappe.ui.Dialog({ title: __('Adopt policy library'), fields: [
                { fieldname: 'only_mandatory', label: __('Mandatory baseline only'), fieldtype: 'Check', default: 1 },
                { fieldtype: 'HTML', options: `<p class="text-muted">${__('Creates a draft policy for this client from each active library entry. Policies that already exist are kept.')}</p>` }],
                primary_action_label: __('Adopt'), primary_action(v) {
                    frappe.call('alphax_grc_suite.consulting.client_actions.adopt_policy_library', { client: frm.doc.name, only_mandatory: v.only_mandatory }).then((r) => {
                        d.hide(); const m = r.message || {};
                        frappe.msgprint(__('{0} policies created, {1} already existed.', [(m.created || []).length, (m.existing || []).length]));
                    });
                } });
            d.show();
        }, G);
        frm.add_custom_button(__('Start questionnaire'), () => {
            frappe.prompt({ fieldname: 'template', label: __('Assessment Template'), fieldtype: 'Link', options: 'GRC Assessment Template', reqd: 1 }, (v) =>
                frappe.call('alphax_grc_suite.consulting.client_actions.start_assessment_run', { template: v.template, client: frm.doc.name, customer_country: frm.doc.country })
                    .then((r) => frappe.set_route('Form', 'GRC Assessment Run', r.message)), __('Start questionnaire'));
        }, G);
        frm.add_custom_button(__('NCA Templates Library'), () => frappe.set_route('grc-nca-templates'), G);
        frm.add_custom_button(__('Framework Dashboard'), () => frappe.set_route('grc-framework-dashboard'), G);
        frm.add_custom_button(__('Consultant Cockpit'), () => frappe.set_route('grc-consultant-inbox'), G);
    },
});
