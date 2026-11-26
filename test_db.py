from app.db import create_ticket, get_history, init_db, list_tickets, save_message

init_db()
save_message("demo", "user", "Where is my order?")
save_message("demo", "assistant", "Please share your order ID.")
save_message("demo", "user", "ORD1001")

print(get_history("demo"))
ticket_id = create_ticket("demo", "The refund amount is wrong", "dispute")
print("created ticket", ticket_id)
print(list_tickets("open"))