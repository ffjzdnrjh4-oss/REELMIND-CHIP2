# Security Policy

## Scope
This repository is a research and engineering scaffold. Do not submit credentials, session cookies, API tokens, private keys, recovery codes, or personal account exports.

## Reporting
For security issues in project code or dependencies, do not publish exploit details or secrets in public issues. Contact the repository owner privately through an appropriate GitHub security reporting channel.

## Development hygiene
- Keep secrets out of source control.
- Use environment variables or a local secret manager for local development.
- Redact identifiers and personal data from experiment artifacts.
- Review dependencies, licenses, and maintenance status before adoption.
- Pin dependencies and update them deliberately.
- Do not build tooling to bypass access controls or evade platform protections.
