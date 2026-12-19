import logging

security_log = logging.getLogger("graintrail.security")
security_log.setLevel(logging.INFO)

if not security_log.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s SECURITY %(message)s"))
    security_log.addHandler(handler)


def mask(phone: str) -> str:
    return phone[:5] + "****" + phone[-2:]