# Mock order database (synthetic data)
ORDERS = {
    "ORD1001": {
        "status": "Shipped",
        "detail": "Your order ORD1001 has shipped and is in transit.",
        "delayed": False,
    },
    "ORD1002": {
        "status": "Delivered",
        "detail": "Your order ORD1002 was delivered.",
        "delayed": False,
    },
    "ORD1003": {
        "status": "Delayed",
        "detail": "Your order ORD1003 is past its estimated delivery date.",
        "delayed": True,
    },
}