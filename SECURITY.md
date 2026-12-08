# Security

## Reporting

Report a vulnerability privately to **security@deskfleet.dev**. Do not open a
public issue for a suspected token leak, permission bypass, or credential
exposure.

Include:

- affected version
- MCP host and operating system
- reproduction steps
- impact
- whether any token or owner data was exposed

## Token handling

The server reads `DESKFLEET_TOKEN` (or `DESKBOT_OWNER_TOKEN`) from the process
environment. It does not write the token to disk or include it in tool output.
The MCP host is responsible for keeping the environment secret.

Use a scoped owner automation token, never a provider API key or account
password. Revoke a token immediately if it is exposed.

## Deliberate boundaries

This package has no ability to:

- merge or deploy code
- change provider credentials
- read another owner's data without a Deskfleet permission
- bypass Deskfleet scopes, quotas, or exact-commit checks

Those controls live in the Deskfleet service, not in this client.
