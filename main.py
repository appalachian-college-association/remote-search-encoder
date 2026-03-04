# main.py
from flask import Flask, request, jsonify, redirect
import urllib.parse
import logging
import json
import sys
import time
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
try:
    load_dotenv()
except Exception as e:
    logging.warning(f"Failed to load .env file: {e}")

# Initialize Flask app
app = Flask(__name__)

# Configure structured logging
def setup_cloud_logging():
    """Configure logging for both local development and Cloud Run"""
    
    class JsonFormatter(logging.Formatter):
        def format(self, record):
            # Enhanced log entry with URL encoding details
            log_entry = {
                'severity': record.levelname,
                'message': record.getMessage(),
                'timestamp': self.formatTime(record),
                'original_url': getattr(record, 'original_url', None),
                'encoded_url': getattr(record, 'encoded_url', None),
                'final_url': getattr(record, 'final_url', None),
                'referrer': getattr(record, 'referrer', None),
                'processing_time_ms': getattr(record, 'processing_time_ms', None),
                'error_type': getattr(record, 'error_type', None),
                'error_message': getattr(record, 'error_message', None)
            }
            return json.dumps({k: v for k, v in log_entry.items() if v is not None})

    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)  # Set to DEBUG for more detailed logs
    logger.handlers = []
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    
    return logger

# Initialize the logger
logger = setup_cloud_logging()

# Helpers
def _normalize_host(netloc: str) -> str:
    """
    Normalize a network location/host for consistent comparisons:
    - drop userinfo and port
    - lower-case
    - convert IDNs to punycode (idna)
    - handle en-dashes and special characters properly
    """
    if not netloc:
        return ""
    # Drop userinfo if present
    host = netloc.split("@")[-1]
    # Drop port
    host = host.split(":")[0]
    try:
        # Handle unicode characters properly (including en-dashes)
        host = host.encode("idna").decode()
    except (UnicodeError, UnicodeDecodeError):
        # If idna fails, keep original but still normalize case
        pass
    return host.lower()

# Conservative caps to avoid spending cycles on huge inputs
MAX_REQUEST_URL_LEN = 4096
MAX_ENCODED_URL_LEN = 8192

# Configuration
class Config:
    """Configuration management for URL Proxy service."""
    
    # Class variables need to be defined before being used
    IS_PRODUCTION = os.getenv('FLASK_ENV') == 'production'
    DEFAULT_HOSTS = {
        'search.ebscohost.com',
        'research.ebsco.com',
        'www.proquest.com',
        'search.proquest.com',
        'link.gale.com',
        'go.gale.com',
        'gateway.ovid.com'
    }
    
    # Use IS_PRODUCTION in the VALID_HOSTS definition
    _env_hosts = os.getenv('VALID_HOSTS', '')
    VALID_HOSTS = set()
    if _env_hosts:
        for host in _env_hosts.split(','):
            host_clean = host.strip()
            if host_clean:
                # Don't add localhost in production
                if not (IS_PRODUCTION and 'localhost' in host_clean):
                    VALID_HOSTS.add(_normalize_host(host_clean))
    else:
        VALID_HOSTS = {_normalize_host(h) for h in DEFAULT_HOSTS}
    
    # OpenAthens configuration with validation
    try:
        _oa_raw = json.loads(os.getenv('OPENATHENS_PREFIXES', '{}'))
        # Normalize keys to exact host matches; accept only https prefixes
        OPENATHENS_PREFIXES = {}
        for k, v in _oa_raw.items():
            nk = _normalize_host(k.strip())
            if not nk:
                logger.warning('Empty OpenAthens domain key ignored', extra={'original_key': k})
                continue
            if isinstance(v, str) and v.startswith("https://"):
                OPENATHENS_PREFIXES[nk] = v
            else:
                logger.warning(
                    'Ignoring non-https OpenAthens prefix',
                    extra={'ref_domain': k, 'prefix': v}
                )
        
        if not OPENATHENS_PREFIXES:
            logger.warning(
                'No OpenAthens prefixes configured; strict mode will reject requests',
                extra={'config_status': 'missing_prefixes'}
            )
        else:
            logger.info(f'Loaded {len(OPENATHENS_PREFIXES)} OpenAthens prefixes')
    except json.JSONDecodeError as e:
        logger.error(
            'Failed to parse OPENATHENS_PREFIXES environment variable',
            extra={
                'error_type': 'json_decode_error',
                'error_message': str(e)
            }
        )
        OPENATHENS_PREFIXES = {}

    # ProQuest account ID configuration
    try:
        _pq_raw = json.loads(os.getenv('PROQUEST_SUFFIXES', '{}'))
        PROQUEST_SUFFIXES = {}
        for k, v in _pq_raw.items():
            nk = _normalize_host(k.strip())
            if nk and isinstance(v, str) and v.strip():
                PROQUEST_SUFFIXES[nk] = v.strip()
        if PROQUEST_SUFFIXES:
            logger.info(f'Loaded {len(PROQUEST_SUFFIXES)} ProQuest account IDs')
        else:
            logger.warning('No ProQuest suffixes configured')
    except json.JSONDecodeError as e:
        logger.error(
            'Failed to parse PROQUEST_SUFFIXES environment variable',
            extra={'error_type': 'json_decode_error', 'error_message': str(e)}
        )
        PROQUEST_SUFFIXES = {}
    
    # Load valid referrers from environment variable
    _env_referrers = os.getenv('VALID_REFERRER', '')
    VALID_REFERRERS = set()
    if _env_referrers:
        for ref in _env_referrers.split(','):
            ref_clean = ref.strip()
            if ref_clean:
                VALID_REFERRERS.add(_normalize_host(ref_clean))
    
    # Add proxy domain to valid hosts if configured
    PROXY_DOMAIN = os.getenv('PROXY_DOMAIN', '').strip('/')
    if PROXY_DOMAIN:
        # Normalize to keep VALID_HOSTS comparisons consistent
        VALID_HOSTS.add(_normalize_host(PROXY_DOMAIN))

    @classmethod
    def get_openathens_prefix(cls, referrer):
        """Get OpenAthens prefix for given referrer with enhanced logging"""
        if not referrer:
            logger.info('No referrer provided - no OpenAthens prefix available')
            return None
        
        # Exact host match after normalization
        try:
            ref_host = _normalize_host(urllib.parse.urlparse(referrer).netloc)
        except Exception as e:
            logger.warning(f'Failed to parse referrer URL: {e}', extra={'referrer': referrer})
            ref_host = ""
        if ref_host and ref_host in cls.OPENATHENS_PREFIXES:
            prefix = cls.OPENATHENS_PREFIXES[ref_host]
            logger.info(
                'Found matching OpenAthens prefix',
                extra={'referrer': referrer, 'prefix': prefix, 'ref_domain': ref_host}
            )
            return prefix

        logger.warning(
            'No matching OpenAthens prefix found for referrer',
            extra={
                'referrer': referrer,
                'ref_host': ref_host,
                'available_domains': list(cls.OPENATHENS_PREFIXES.keys())
            }
        )
        return None
    
    @classmethod
    def get_proquest_suffix(cls, referrer):
        """Get ProQuest account ID for the given referrer, or None if not configured."""
        if not referrer:
            return None
        try:
            ref_host = _normalize_host(urllib.parse.urlparse(referrer).netloc)
        except Exception as e:
            logger.warning(f'Failed to parse referrer for ProQuest suffix: {e}')
            return None
        suffix = cls.PROQUEST_SUFFIXES.get(ref_host)
        if suffix:
            logger.info('Found ProQuest account ID', extra={
                'ref_host': ref_host,
                'account_id': suffix
            })
        else:
            logger.warning('No ProQuest account ID found for referrer', extra={
                'ref_host': ref_host
            })
        return suffix

def safe_decode_url(url):
    """Safely decode a URL that may have multiple layers of encoding"""
    if not url:
        raise ValueError("Empty URL provided")

    prev_url = None
    current_url = url
    decode_count = 0
    max_decodes = 5  # Prevent infinite loops
    
    while prev_url != current_url and decode_count < max_decodes:
        prev_url = current_url
        try:
            # Try unquote_plus first (handles + as space), then regular unquote
            try:
                current_url = urllib.parse.unquote_plus(prev_url)
            except Exception:
                current_url = urllib.parse.unquote(prev_url)
            decode_count += 1
        except Exception as e:
            logger.error('URL decoding error', extra={
                'error_type': type(e).__name__,
                'url': url,
                'decode_count': decode_count,
                'error_message': str(e)
            })
            break
    
    return current_url

def strip_proxy_url(url):
    """
    Remove proxy prefix if present and extract the target URL.
    Enhanced to handle various proxy URL formats.
    """
    if not Config.PROXY_DOMAIN:
        return url
        
    patterns = [
        f"{Config.PROXY_DOMAIN}/login?url=",
        f"{Config.PROXY_DOMAIN}?url=",
        f"{Config.PROXY_DOMAIN}/",
        f"http://{Config.PROXY_DOMAIN}/",
        f"https://{Config.PROXY_DOMAIN}/"
    ]
    
    original_url = url
    for pattern in patterns:
        if pattern in url:
            parts = url.split(pattern, 1)  # Only split on first occurrence
            if len(parts) > 1:
                logger.debug('Stripped proxy URL', extra={
                    'original_url': original_url,
                    'stripped_url': parts[1],
                    'pattern_matched': pattern
                })
                return parts[1]
    
    return url

def extract_url_from_request(request_url):
    """Extract and process the URL from the full request URL with enhanced error handling"""
    try:
        if not request_url or len(request_url) > MAX_REQUEST_URL_LEN:
            raise ValueError("Request too large or empty")

        # Log the raw request URL
        logger.debug('Processing raw request URL', extra={'raw_url': request_url})
        parsed = urllib.parse.urlparse(request_url)
        raw_query = parsed.query
        
        url_start = raw_query.find("url=")
        if url_start == -1:
            raise ValueError("No URL parameter found in request")
            
        # Take everything after "url=" - this preserves the complete target URL     
        encoded_url = raw_query[url_start + 4:]
        
        # DO NOT look for '&' to truncate - the target URL legitimately contains '&'
        # The proxy service only accepts one parameter: url=<complete_target_url>
        
        if len(encoded_url) > MAX_ENCODED_URL_LEN:
            raise ValueError("Encoded URL parameter too large")
        
        # Do NOT decode the URL. OCLC Discovery sends URLs that are already
        # properly percent-encoded (e.g., spaces as %20, accented chars as %C3%xx).
        # Decoding and re-encoding loses a layer: %20 becomes a literal space,
        # which re-encodes to %20 (single layer), causing OpenAthens to see an
        # invalid URL with a literal space. By skipping decode here, urllib.parse.quote
        # later will correctly double-encode: %20 -> %2520, so OpenAthens decodes
        # back to %20 (valid). EBSCO was unaffected because its URLs never have
        # spaces in query parameters.
        
        logger.debug('URL extracted successfully', extra={
            'encoded_url_length': len(encoded_url),
            'encoded_url_preview': encoded_url[:100] + '...' if len(encoded_url) > 100 else encoded_url
        })
        
        return encoded_url
        
    except Exception as e:
        logger.error("URL extraction error", extra={
            'error_type': type(e).__name__,
            'error_message': str(e)
        })
        raise

def verify_request(url, referrer=None):
    """Combined security checks with enhanced logging"""
    try:
        if not url:
            logger.warning('Empty URL provided')
            return False
        
        parsed_url = urllib.parse.urlparse(url)
        target_host = _normalize_host(parsed_url.netloc)

        if target_host not in Config.VALID_HOSTS:
            logger.warning('Invalid host detected', extra={
                'target_host': target_host,
                'valid_hosts': list(Config.VALID_HOSTS)
            })
            return False

        # Normalize referrer host if present
        ref_host = ""
        if referrer:
            try:
                ref_host = _normalize_host(urllib.parse.urlparse(referrer).netloc)
            except Exception as e:
                logger.warning(f'Failed to parse referrer: {e}', extra={'referrer': referrer})
                ref_host = ""

        # If referrers are configured, require an exact host match
        if Config.VALID_REFERRERS:
            if not ref_host or ref_host not in Config.VALID_REFERRERS:
                logger.warning('Invalid referrer', extra={
                    'referrer': referrer,
                    'ref_host': ref_host,
                    'valid_referrers': list(Config.VALID_REFERRERS)
                })
                return False

        # Scheme policy:
        # - Prefer https
        # - Allow http ONLY if the referrer is trusted (Discovery) as requested
        if parsed_url.scheme not in ("http", "https"):
            logger.warning('Unsupported URL scheme', extra={'scheme': parsed_url.scheme})
            return False
        if parsed_url.scheme == "http" and Config.VALID_REFERRERS:
            if not ref_host or ref_host not in Config.VALID_REFERRERS:
                logger.warning('HTTP target blocked for untrusted referrer', extra={
                    'referrer': referrer, 'target': url
                })
                return False
            
        return True
        
    except Exception as e:
        logger.error('Request verification error', extra={
            'error_type': type(e).__name__,
            'url': url,
            'referrer': referrer,
            'error_message': str(e)
        })
        return False

@app.route('/encode', methods=['GET'])
def encode_url():
    try:
        start_time = time.time()
        
        # Log incoming request (without sensitive data)
        logger.debug('Received encoding request', extra={
            'has_referrer': bool(request.referrer),
            'query_params': list(request.args.keys())
        })
        
        referrer = request.referrer
        
        try:
            target_url = strip_proxy_url(extract_url_from_request(request.url))
            logger.info('URL extracted successfully')
        except ValueError as e:
            logger.error('URL extraction failed', extra={
                'error_type': type(e).__name__,
                'error_message': str(e)
            })
            return jsonify({'error': str(e)}), 400
        
        if not verify_request(target_url, referrer):
            logger.error('URL validation failed')
            return jsonify({'error': 'Invalid request parameters'}), 403

        try:
            # Encode the URL for OpenAthens
            # For ProQuest URLs, append accountid before encoding
            url_to_encode = target_url
            if _normalize_host(urllib.parse.urlparse(target_url).netloc) == 'search.proquest.com':
                pq_suffix = Config.get_proquest_suffix(referrer)
                if pq_suffix:
                    url_to_encode = f"{target_url}&accountid={pq_suffix}"
                    logger.info('Appended ProQuest account ID', extra={'account_id': pq_suffix})
                else:
                    logger.warning('ProQuest URL detected but no account ID found for this referrer')

            # Encode the URL for OpenAthens
            encoded_url = urllib.parse.quote(url_to_encode, safe='')
            openathens_prefix = Config.get_openathens_prefix(referrer)

            # Fail closed if no prefix is configured for this referrer
            if not openathens_prefix:
                logger.error('Missing OpenAthens prefix for referrer')
                return jsonify({'error': 'No OpenAthens prefix configured for this referrer'}), 400
            
            # Require https for prefixes (any other scheme is a server misconfiguration)
            if not openathens_prefix.startswith("https://"):
                logger.error('Invalid OpenAthens prefix scheme', extra={'prefix': openathens_prefix})
                return jsonify({'error': 'Invalid OpenAthens prefix (must be https)'}), 500
            
            final_url = f"{openathens_prefix}?url={encoded_url}"
            
            processing_time = time.time() - start_time
            logger.info('URL processing complete', extra={
                'processing_time_ms': round(processing_time * 1000),
                'openathens_prefix': openathens_prefix,
                'success': True
            })
            
            return redirect(final_url, code=302)
            
        except Exception as e:
            logger.error('URL encoding error', extra={
                'error_type': type(e).__name__,
                'error_message': str(e)
            })
            return jsonify({'error': str(e)}), 400
            
    except Exception as e:
        logger.error('Unexpected error', extra={
            'error_type': type(e).__name__,
            'error_message': str(e)
        })
        return jsonify({'error': 'Processing error'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Enhanced health check endpoint for Cloud Run"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'environment': os.getenv('FLASK_ENV', 'production'),
        'config_status': {
            'openathens_prefixes_configured': len(Config.OPENATHENS_PREFIXES),
            'valid_hosts_count': len(Config.VALID_HOSTS),
            'valid_referrers_count': len(Config.VALID_REFERRERS),
            'proxy_domain_configured': bool(Config.PROXY_DOMAIN)
        }
    }), 200

if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Enhanced startup logging
    logger.info('Starting URL Proxy service', extra={
        'port': port,
        'debug_mode': debug_mode,
        'environment': os.getenv('FLASK_ENV', 'production'),
        'openathens_prefixes_configured': len(Config.OPENATHENS_PREFIXES),
        'valid_hosts_count': len(Config.VALID_HOSTS),
        'valid_referrers_count': len(Config.VALID_REFERRERS),
        'proxy_domain': Config.PROXY_DOMAIN
    })
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug_mode
    )
