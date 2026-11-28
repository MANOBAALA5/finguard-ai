from app.config import settings
from app.database import get_customer_profile
from app.schemas import TransactionEvent


def evaluate_fast_path(txn: TransactionEvent) -> tuple[bool, list[str]]:
    """
    Deterministic <1ms pre-screen filter.
    Returns (is_suspicious, triggered_flags).
    """
    flags: list[str] = []
    profile = get_customer_profile(txn.user_id)

    # Rule 1: Absolute high-value threshold
    if txn.amount_inr >= settings.HIGH_VALUE_THRESHOLD_INR:
        flags.append(f"HIGH_VALUE_AMOUNT (INR {txn.amount_inr:,.0f} >= {settings.HIGH_VALUE_THRESHOLD_INR:,.0f})")

    if profile:
        # Rule 2: Account already frozen
        if profile["account_status"] == "FROZEN":
            flags.append("ACCOUNT_ALREADY_FROZEN")

        # Rule 3: Spend spike (> 5x customer's historical average)
        if txn.amount_inr > (profile["avg_spend_inr"] * 5):
            flags.append(f"SPEND_SPIKE ({txn.amount_inr / profile['avg_spend_inr']:.1f}x customer average)")

        # Rule 4: Geo-location anomaly
        if txn.city.lower() != profile["home_city"].lower():
            flags.append(f"GEO_MISMATCH (Expected {profile['home_city']}, got {txn.city})")

        # Rule 5: Unrecognized device fingerprint
        if txn.device_id != profile["known_device"]:
            flags.append(f"NEW_DEVICE ({txn.device_id} != {profile['known_device']})")
    else:
        flags.append("UNKNOWN_CUSTOMER_ID")

    is_suspicious = len(flags) > 0
    return is_suspicious, flags