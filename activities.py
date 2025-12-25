from temporalio import activity


@activity.defn
async def validate_order(orderId: str, items: list):
    totalAmount = sum(int(item["qty"]) * int(item["price"]) for item in items)
    print(f"[validate_order] orderId={orderId}, totalAmount={totalAmount}")
    return {
        "orderId": orderId,
        "totalAmount": totalAmount
    }

@activity.defn
async def calculate_shipping(orderId: str, totalAmount: int, destination: str):
    shippingCost = int(totalAmount * 0.1) if destination.upper() == "US" else int(totalAmount * 0.2)
    print(f"[calculate_shipping] orderId={orderId}, shippingCost={shippingCost}")
    return {
        "orderId": orderId,
        "totalAmount": totalAmount,
        "shippingCost": shippingCost
    }


@activity.defn
async def send_email(to: str, subject: str, body: str):
    print(f"[send_email] To: {to}\nSubject: {subject}\nBody:\n{body}")
    return {
        "to": to,
        "subject": subject,
        "body": body,
        "status": "sent"
    }
