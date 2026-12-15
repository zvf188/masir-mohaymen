
from contextlib import asynccontextmanager
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, FiniteFloat, Field

from database import load_saved_map, update_traffic
from spatial_grid import SpatialGrid
from routing import Routing
from matching import Matching
from ride_queue import RideQueue


class RouteRequest(BaseModel):
    start: tuple[FiniteFloat, FiniteFloat]
    destination: tuple[FiniteFloat, FiniteFloat]
    optimize: Literal["distance", "time"] = "distance"


class TrafficRequest(BaseModel):
    trafficFactor: FiniteFloat = Field(ge=1)


class RideInput(BaseModel):
    riderId: str = Field(min_length=1)
    start: tuple[FiniteFloat, FiniteFloat]
    destination: tuple[FiniteFloat, FiniteFloat]
    maxDetourPct: FiniteFloat = Field(default=25, ge=0)
    maxWaitSec: FiniteFloat = Field(gt=0)


@asynccontextmanager
async def lifespan(app):
    nodes, edges = load_saved_map()

    app.state.nodes = nodes
    app.state.edges = edges

    app.state.grid = SpatialGrid(nodes)
    app.state.routing = Routing(nodes, edges)

    app.state.lock = Lock()

    app.state.matching = Matching(
        app.state.routing
    )

    app.state.ride_queue = RideQueue(
        app.state.routing,
        app.state.matching,
        app.state.lock
    )

    app.state.ride_queue.start_worker()

    try:
        yield
    finally:
        app.state.ride_queue.stop_worker()


app = FastAPI(lifespan=lifespan)


@app.get("/")
def home():
    return {
        "message": "Service is running",
        "nodes": len(app.state.nodes),
        "edges": len(app.state.edges)
    }


@app.post("/routes")
def find_route(request: RouteRequest):
    start_node = app.state.grid.find_nearest(
        request.start[0],
        request.start[1]
    )

    destination_node = app.state.grid.find_nearest(
        request.destination[0],
        request.destination[1]
    )

    with app.state.lock:
        result = app.state.routing.shortest_path(
            start_node.id,
            destination_node.id,
            request.optimize
        )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No route found"
        )

    return result


@app.patch("/edges/{from_node}/{to_node}")
def change_traffic(
    from_node: str,
    to_node: str,
    request: TrafficRequest
):
    with app.state.lock:
        target_edge = None

        for edge in app.state.routing.graph.get(from_node, []):
            if edge.to_node == to_node:
                target_edge = edge
                break

        if target_edge is None:
            raise HTTPException(
                status_code=404,
                detail="Edge not found"
            )

        update_traffic(
            from_node,
            to_node,
            request.trafficFactor
        )

        target_edge.traffic_factor = request.trafficFactor

        app.state.ride_queue.invalidate_traffic_locked()

        return {
            "from": from_node,
            "to": to_node,
            "trafficFactor": target_edge.traffic_factor,
            "timeSec": target_edge.get_time()
        }


@app.post("/rides", status_code=201)
def create_ride(request: RideInput):
    start_node = app.state.grid.find_nearest(
        request.start[0],
        request.start[1]
    )

    destination_node = app.state.grid.find_nearest(
        request.destination[0],
        request.destination[1]
    )

    try:
        request_id = app.state.ride_queue.submit(
            request.riderId,
            start_node.id,
            destination_node.id,
            request.maxDetourPct,
            request.maxWaitSec
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "requestId": request_id
    }


@app.get("/rides/{request_id}")
def get_ride(request_id: str):
    result = app.state.ride_queue.get_status(
        request_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Ride request not found"
        )

    return result
