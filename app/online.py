"""How the program connects to web sites safely."""
import ssl
import sys


def context():
    """The rules for checking that a web site is who it says it is.

    Windows starts with few certificates and gets the others when something asks Windows to check a site. Python only
    looks at the ones already there, so on a new PC it turns good sites away. truststore has Windows do the checking.
    """
    if sys.platform == "win32":
        try:
            import truststore
            return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except ImportError:         # run from the source without it
            pass
    return ssl.create_default_context()
