"""Paramètres communs des scripts du chapitre 28 (variables d'environnement, valeurs du lab par défaut)."""
import os

HOST = os.environ.get("NC_HOST", "192.168.250.1")          # R1 (c8000v) vu depuis la toolbox
USER = os.environ.get("NC_USER", "api")
PASS = os.environ.get("NC_PASS", "NetCorpApi1")
VERIFY_TLS = os.environ.get("NC_VERIFY_TLS", "0") == "1"   # certificat auto-signé du routeur : vérification désactivée dans le lab
RESTCONF = os.environ.get("RESTCONF_BASE", f"https://{HOST}/restconf")
HEADERS = {"Accept": "application/yang-data+json", "Content-Type": "application/yang-data+json"}


def quiet_tls_warnings():
    if not VERIFY_TLS:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
