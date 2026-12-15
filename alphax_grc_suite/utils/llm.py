"""Provider-agnostic chat completion. Kept for existing callers; delegates to the AI gateway (GRC AI Provider),
falling back to the single endpoint in GRC Settings when no provider record exists."""


def enabled():
	from alphax_grc_suite.ai import gateway

	return gateway.is_enabled()


def chat(messages, json_mode=True, timeout=90):
	from alphax_grc_suite.ai import gateway

	return gateway.chat(messages, json_mode=json_mode, timeout=timeout)
