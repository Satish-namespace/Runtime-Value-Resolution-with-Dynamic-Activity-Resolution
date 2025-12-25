from activities import validate_order, calculate_shipping, send_email

ACTIVITY_REGISTRY = {
    "validate_order": validate_order,
    "calculate_shipping": calculate_shipping,
    "send_email": send_email,
}
