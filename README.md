# OCLC Discovery URL Encoding Proxy

## Overview
This proxy service addresses an integration challenge between OCLC Discovery and OpenAthens authentication. It properly encodes remote database search URLs from OCLC Discovery to ensure compatibility with OpenAthens authentication flows.

## Acknowledgments
This project was developed with assistance from Anthropic's Claude AI, which helped with:
- Code generation and implementation
- Error handling and security improvements
- Documentation creation and refinement
- Project structure and best practices

The core functionality requirements, security specifications, and institutional needs were defined based on OCLC Discovery and OpenAthens integration requirements. All code has been reviewed, tested, and validated to ensure it meets our security and functionality requirements.

### Problem Statement
When users access remote databases through OCLC Discovery, some URLs require specific encoding to work correctly with OpenAthens authentication. This proxy service:
- Intercepts database URLs from OCLC Discovery
- Properly encodes URLs for OpenAthens compatibility
- Redirects users through their institution's OpenAthens authentication path
- Validates requests against allowed domains and referrers

### Security Features
- Request validation against allowed domains
- Referrer checking to ensure requests come from authorized OCLC Discovery instances
- Environment-based configuration for institutional settings
- No storage or logging of user credentials
- Limited to specific database domains (EBSCO, ProQuest, etc.)

## Technical Details

### Prerequisites
- Python 3.9+
- Docker Desktop for Windows
- Google Cloud SDK
- Access to Google Cloud Platform project

### Local Development Setup
```cmd
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run locally
python main.py
```

### Configuration
Create a `.env` file with your institution's settings:
```plaintext
FLASK_ENV=production
PROXY_DOMAIN=proxy.yourinstitution.edu
VALID_REFERRER=yourinstitution.on.worldcat.org
VALID_HOSTS=search.ebscohost.com,search.proquest.com
FLASK_DEBUG=False
```

### Deployment
The service is designed to run on Google Cloud Run. See `deploy.bat` for deployment steps.

## Support
For issues or questions related to this URL encoding proxy:

### OCLC Discovery Integration Issues
1. First, verify the issue is related to URL encoding by checking the encoded URL in your browser's developer tools
2. Contact your OCLC support representative with:
   - Example URL that failed
   - Your institution's OpenAthens configuration
   - Timestamp of the failure
   - Any error messages received

### Technical Issues
1. Check existing issues in the GitHub repository
2. When creating a new issue, include:
   - Description of the problem
   - Steps to reproduce
   - Expected behavior
   - Actual behavior
   - Environment details (OS, Python version)
   - Relevant logs (with sensitive information removed)

### Implementation Support
For institutions wanting to implement this proxy:
1. Review the documentation and configuration requirements
2. Test in a development environment first
3. Contact your OpenAthens representative to verify the implementation
4. Reach out through GitHub issues for technical questions

## License
This project is licensed under the MIT License:

```
MIT License

Copyright (c) [2024] [Your Institution Name]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

This license was chosen because it:
- Allows other institutions to freely use and modify the code
- Provides clear terms for reuse and modification
- Includes a liability disclaimer
- Is widely recognized and accepted in the open-source community