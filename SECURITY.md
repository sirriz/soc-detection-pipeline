# SECURITY.md

## Vulnerability Reporting

If you discover a security vulnerability in this project, please email security@example.com with:

- Description of the vulnerability
- Steps to reproduce (if applicable)
- Potential impact assessment
- Suggested fix (if available)

**Please do not open public GitHub issues for security vulnerabilities.**

## Data Security

This project:

- ✅ Uses synthetic data only (no production secrets or credentials)
- ✅ Includes no hardcoded API keys, database passwords, or access tokens
- ✅ Contains no personally identifiable information (PII)
- ✅ Implements secure handling of file paths and sensitive fields in error messages
- ✅ Follows Python security best practices (input validation, safe datetime handling)

## Code Quality & Dependencies

- All dependencies are from official PyPI repositories
- Regular dependency updates are applied
- No suspicious or unmaintained dependencies included
- Code follows Python security linting standards

## Testing

- Unit tests include security-relevant scenarios (malformed inputs, edge cases)
- Error handling prevents information disclosure in exceptions
- Logging is configured to avoid sensitive data leakage

## Recommendations for Production Use

When deploying to production:

1. **Integrate with live SIEM**: Replace synthetic data with actual event streams
2. **Secure configuration management**: Use environment variables or secrets vaults (AWS Secrets Manager, Azure Key Vault) for API keys
3. **Access control**: Implement authentication/authorization for CLI and file access
4. **Audit logging**: Log all rule changes, alert actions, and user interactions
5. **Encryption**: Encrypt alert and incident data at rest and in transit
6. **Rate limiting**: Add rate limiting to prevent DoS on API endpoints
7. **Input validation**: Validate all external inputs (YAML rules, event data)

## License

MIT License 2026
