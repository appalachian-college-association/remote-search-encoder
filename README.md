# OCLC Discovery URL Encoding Proxy

## Overview
This proxy service addresses an integration challenge between OCLC Discovery and OpenAthens authentication. It properly encodes remote database search URLs from OCLC Discovery to ensure compatibility with OpenAthens authentication flows.

### Problem Statement
When users access remote databases through OCLC Discovery, some URLs require specific encoding to work correctly with OpenAthens authentication. This proxy service:
- Intercepts database URLs from OCLC Discovery
- Properly encodes URLs for OpenAthens compatibility  
- Redirects users through their institution's OpenAthens authentication path
- Validates requests against allowed domains and referrers

### Use Cases
- Academic libraries using OCLC Discovery with OpenAthens authentication
- Institutions experiencing authentication failures with remote database links
- Library consortiums needing centralized URL encoding for multiple member institutions

## Features

### Security
- Request validation against configurable allowed domains
- Referrer checking to ensure requests come from authorized OCLC Discovery instances
- Environment-based configuration for institutional settings
- No storage or logging of user credentials
- Restricted to specific database domains (EBSCO, ProQuest, Gale, etc.)

### Multi-Institution Support
- Configurable OpenAthens prefixes for different institutions
- Support for library consortiums with multiple member libraries
- Flexible domain and referrer validation

### Monitoring & Operations
- Structured JSON logging for Cloud environments
- Health check endpoint for monitoring
- Detailed error handling and logging

## Quick Start

### Prerequisites
- Python 3.9+
- Flask web framework

### Local Development
```bash
# Clone the repository
git clone https://github.com/appalachian-college-association/remote-search-encoder
cd remote-search-encoder

# Create virtual environment
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac  
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create environment configuration
cp .env.example .env
# Edit .env with your institution's settings

# Run locally
python main.py
```

### Basic Configuration
Create a `.env` file with your institution's settings:

```plaintext
FLASK_ENV=development
FLASK_DEBUG=True
VALID_REFERRER=yourinstitution.on.worldcat.org
VALID_HOSTS=search.ebscohost.com,search.proquest.com,link.gale.com
OPENATHENS_PREFIXES={"yourinstitution.on.worldcat.org":"https://go.openathens.net/redirector/yourinstitution.edu"}
```

### Testing
Test the proxy with a sample URL:
```
http://localhost:8080/encode?url=https://search.ebscohost.com/login.aspx?direct=true
```

## Configuration Reference

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `FLASK_ENV` | Environment (development/production) | `production` |
| `FLASK_DEBUG` | Enable debug mode (development only) | `False` |
| `VALID_REFERRER` | Comma-separated list of allowed OCLC Discovery domains | `institution.on.worldcat.org` |
| `VALID_HOSTS` | Comma-separated list of allowed target database domains | `search.ebscohost.com,search.proquest.com` |
| `OPENATHENS_PREFIXES` | JSON mapping of referrer domains to OpenAthens URLs | See example below |
| `PROXY_DOMAIN` | Your proxy domain (optional) | `proxy.institution.edu` |

### OpenAthens Configuration
The `OPENATHENS_PREFIXES` should be a JSON object mapping OCLC Discovery domains to OpenAthens redirector URLs:

```json
{
  "institution1.on.worldcat.org": "https://go.openathens.net/redirector/institution1.edu",
  "institution2.on.worldcat.org": "https://go.openathens.net/redirector/institution2.edu"
}
```

### Supported Database Domains
By default, the proxy supports these database providers:
- EBSCO (search.ebscohost.com, research.ebsco.com)
- ProQuest (search.proquest.com, www.proquest.com)
- Gale (link.gale.com, go.gale.com)
- Ovid (gateway.ovid.com)

Add additional domains to `VALID_HOSTS` as needed.

## Deployment Options

This Flask application can be deployed on various platforms:

### Cloud Platforms
- **Google Cloud Run** - Serverless container platform
- **AWS App Runner** - Serverless container service  
- **Azure Container Instances** - Managed container service
- **Heroku** - Platform-as-a-service
- **DigitalOcean App Platform** - Managed application platform

### Traditional Hosting
Deploy as a standard Flask application with any WSGI server:

```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:8080 main:app
```

## API Reference

### Endpoints

#### `GET /encode`
Encodes a database URL for OpenAthens authentication.

**Parameters:**
- `url` (required) - The database URL to encode

**Example:**
```
GET /encode?url=https://search.ebscohost.com/login.aspx?direct=true
```

**Response:**
- `302 Redirect` - Redirects to OpenAthens authentication URL
- `400 Bad Request` - Invalid or missing URL parameter
- `403 Forbidden` - Invalid domain or referrer

#### `GET /health`
Health check endpoint for monitoring.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00.000000",
  "environment": "production",
  "config_status": {
    "openathens_prefixes_configured": 5,
    "valid_hosts_count": 6,
    "valid_referrers_count": 5
  }
}
```

## Monitoring & Logging

The application provides structured JSON logging suitable for cloud log aggregation services. Log entries include:

- Request processing time
- URL encoding details  
- Error information
- Security validation results

For production deployments, monitor the `/health` endpoint and configure alerts for error rates and response times.

## Security Considerations

### Input Validation
- All URLs are validated against allowed domains
- Referrer checking prevents unauthorized usage
- URL length limits prevent denial-of-service attacks

### HTTPS Requirements  
- All OpenAthens prefixes must use HTTPS
- HTTP target URLs are only allowed from trusted referrers

### Rate Limiting
Consider implementing rate limiting at the reverse proxy or load balancer level for production deployments.

## Support

### Implementation Support
For institutions implementing this proxy:
1. Review configuration requirements carefully
2. Test in development environment first  
3. Coordinate with your OpenAthens administrator
4. Monitor logs during initial deployment

### OCLC Integration
If you experience issues with OCLC Discovery integration:
1. Verify the proxy URL is correctly configured in Discovery or Service Configuration Metadata Remote DB
2. Check that your referrer domain is properly configured
3. Contact OCLC support with specific error details

## Acknowledgments

This project was developed with assistance from Anthropic's Claude AI for:
- Code generation and implementation
- Security best practices
- Documentation and project structure

The functional requirements and institutional needs were defined based on real-world OCLC Discovery and OpenAthens integration challenges.

## License

MIT License - See [LICENSE](LICENSE) file for details.

This permissive license allows institutions to freely use, modify, and distribute this software while providing appropriate liability protections.