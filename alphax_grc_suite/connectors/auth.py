# Copyright (c) 2026, Neotec Integrated Solutions
"""Authentication for evidence connectors: OAuth2 client credentials, bearer and header tokens, basic auth,
AWS Signature Version 4 and Google service-account JWT. Tokens are cached per connector for their lifetime."""

import base64
import datetime
import hashlib
import hmac
import json
import time
from urllib.parse import quote

import frappe

_TOKENS = {}


def oauth2_client_credentials(key, token_url, client_id, client_secret, scope=None, form=True, http=None):
	cached = _TOKENS.get(key)
	if cached and cached[1] > time.time() + 60:
		return cached[0]
	data = {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret}
	if scope:
		data["scope"] = scope
	status, _h, text = http("POST", token_url, {"Content-Type": "application/x-www-form-urlencoded"}, None, None, data)
	if status >= 400:
		frappe.throw(f"Token request failed ({status}): {text[:300]}")
	body = json.loads(text)
	token = body.get("access_token")
	_TOKENS[key] = (token, time.time() + int(body.get("expires_in") or 3000))
	return token


def google_service_account(key, credentials_json, scope, subject=None, http=None):
	cached = _TOKENS.get(key)
	if cached and cached[1] > time.time() + 60:
		return cached[0]
	import jwt

	creds = json.loads(credentials_json)
	now = int(time.time())
	claims = {"iss": creds["client_email"], "scope": scope, "aud": creds.get("token_uri") or "https://oauth2.googleapis.com/token",
		"iat": now, "exp": now + 3600}
	if subject:
		claims["sub"] = subject
	assertion = jwt.encode(claims, creds["private_key"], algorithm="RS256")
	status, _h, text = http("POST", claims["aud"], {"Content-Type": "application/x-www-form-urlencoded"}, None, None,
		{"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion})
	if status >= 400:
		frappe.throw(f"Google token request failed ({status}): {text[:300]}")
	body = json.loads(text)
	_TOKENS[key] = (body["access_token"], now + int(body.get("expires_in") or 3600))
	return body["access_token"]


def basic(user, password):
	return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


def _sign(key, msg):
	return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def sigv4_headers(method, host, path, query, body, region, service, access_key, secret_key, session_token=None,
		extra_headers=None, now=None):
	"""AWS Signature Version 4 for one request. `query` is a dict, `body` the exact bytes sent."""
	t = now or datetime.datetime.utcnow()
	amz_date, date = t.strftime("%Y%m%dT%H%M%SZ"), t.strftime("%Y%m%d")
	payload_hash = hashlib.sha256(body or b"").hexdigest()
	headers = {"host": host, "x-amz-date": amz_date}
	if service == "s3":
		headers["x-amz-content-sha256"] = payload_hash
	if session_token:
		headers["x-amz-security-token"] = session_token
	for k, v in (extra_headers or {}).items():
		headers[k.lower()] = v
	canonical_query = "&".join(f"{quote(str(k), safe='-_.~')}={quote(str(v), safe='-_.~')}" for k, v in sorted((query or {}).items()))
	signed = sorted(headers)
	canonical_headers = "".join(f"{k}:{str(headers[k]).strip()}\n" for k in signed)
	canonical = "\n".join([method, quote(path or "/", safe="/-_.~"), canonical_query, canonical_headers, ";".join(signed), payload_hash])
	scope = f"{date}/{region}/{service}/aws4_request"
	to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])
	k = _sign(_sign(_sign(_sign(("AWS4" + secret_key).encode(), date), region), service), "aws4_request")
	signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
	headers["Authorization"] = f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, SignedHeaders={';'.join(signed)}, Signature={signature}"
	headers.pop("host")
	return headers, canonical_query


def duo_headers(method, host, path, params, ikey, skey, now=None):
	"""Duo Admin API request signature (HMAC-SHA1 over date, method, host, path and sorted parameters)."""
	import email.utils
	from urllib.parse import quote as q

	date = now or email.utils.formatdate()
	canon_params = "&".join(f"{q(str(k), safe='~')}={q(str(v), safe='~')}" for k, v in sorted((params or {}).items()))
	canon = "\n".join([date, method.upper(), host.lower(), path, canon_params])
	sig = hmac.new(skey.encode(), canon.encode(), hashlib.sha1).hexdigest()
	return {"Date": date, "Authorization": basic(ikey, sig)}
