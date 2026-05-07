from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
import networkx as nx

app = FastAPI(title="Coally Pathfinder API")

# --- Data Models ---
class PathfinderRequest(BaseModel):
    origin: str
    destination: str
    max_hops: Optional[int] = Field(default=None, ge=1)
    relation_types: Optional[List[Literal["academic", "professional"]]] = None

class NodeInfo(BaseModel):
    node_id: str
    type: str
    attributes: Optional[Dict[str, Any]] = None

class EdgeInfo(BaseModel):
    from_node: str
    to_node: str
    weight: float
    relation: str
    attributes: Optional[Dict[str, Any]] = None

class PathfinderResponse(BaseModel):
    path: List[NodeInfo]
    edges: List[EdgeInfo]
    total_cost: float

# --- Sample Graph Construction ---
def build_sample_graph():
    G = nx.DiGraph()
    # Add nodes (id, type, attributes)
    G.add_node("inst_1", type="institution", name="University A")
    G.add_node("person_1", type="person", name="Alice")
    G.add_node("company_1", type="company", name="TechCorp")
    G.add_node("role_1", type="role", name="Engineer")
    # Add edges (from, to, weight, relation, attributes)
    G.add_edge("inst_1", "person_1", weight=0.2, relation="studied_at", recency=2)
    G.add_edge("person_1", "company_1", weight=0.5, relation="works_at", recency=1)
    G.add_edge("person_1", "role_1", weight=0.1, relation="has_role", recency=1)
    G.add_edge("role_1", "company_1", weight=0.3, relation="role_in_company", recency=1)
    return G

G = build_sample_graph()

# --- Pathfinding Logic ---
def find_path(graph, origin, destination, max_hops=None, relation_types=None):
    # Filter edges by relation_types if provided
    if relation_types:
        edges_to_remove = [
            (u, v) for u, v, d in graph.edges(data=True)
            if d.get("relation") not in relation_types
        ]
        graph = graph.copy()
        graph.remove_edges_from(edges_to_remove)
    try:
        path = nx.dijkstra_path(graph, origin, destination, weight="weight")
    except nx.NetworkXNoPath:
        raise HTTPException(status_code=404, detail="No path found between origin and destination.")
    if max_hops is not None and len(path) - 1 > max_hops:
        raise HTTPException(status_code=400, detail=f"Path exceeds max_hops={max_hops}.")
    # Build response
    node_infos = [
        NodeInfo(node_id=n, type=graph.nodes[n].get("type", "unknown"), attributes={k: v for k, v in graph.nodes[n].items() if k != "type"})
        for n in path
    ]
    edge_infos = []
    total_cost = 0.0
    for i in range(len(path) - 1):
        u, v = path[i], path[i+1]
        edge_data = graph.get_edge_data(u, v)
        edge_infos.append(EdgeInfo(
            from_node=u,
            to_node=v,
            weight=edge_data["weight"],
            relation=edge_data.get("relation", "unknown"),
            attributes={k: v for k, v in edge_data.items() if k not in ["weight", "relation"]}
        ))
        total_cost += edge_data["weight"]
    return PathfinderResponse(path=node_infos, edges=edge_infos, total_cost=total_cost)

# --- API Endpoint ---
@app.post("/api/v1/pathfinder", response_model=PathfinderResponse)
def pathfinder_endpoint(request: PathfinderRequest):
    return find_path(
        G,
        origin=request.origin,
        destination=request.destination,
        max_hops=request.max_hops,
        relation_types=request.relation_types
    ) 