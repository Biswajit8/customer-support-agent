from app.agents.graph import support_graph

png = support_graph.get_graph().draw_mermaid_png()
with open("architecture.png", "wb") as f:
    f.write(png)
print("saved architecture.png")