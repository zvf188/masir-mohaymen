# Route Planning and Ride Matching

## Setup and Run

Run the following commands from the project root:

```bash
python import_map.py data/sample-map.json
python -m uvicorn main:app --workers 1
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to call the APIs.

## API Examples

### Find a Route — `POST /routes`

Request:
```json
{"start": [0, 0], "destination": [300, 0], "optimize": "distance"}
```
Response (200):
```json
{"from": "A", "to": "D", "path": ["A", "B", "C", "D"], "distanceM": 380, "timeSec": 180}
```

### Update Traffic — `PATCH /edges/B/C`

Request:
```json
{"trafficFactor": 1}
```
Response (200):
```json
{"from": "B", "to": "C", "trafficFactor": 1, "timeSec": 60}
```

### Register a Ride — `POST /rides`

Request:
```json
{"riderId": "maryam", "start": [0, 0], "destination": [300, 0], "maxDetourPct": 25, "maxWaitSec": 30}
```
Response (201, example ID):
```json
{"requestId": "a51b763e-12ab-4e21-9c33-87654abcd123"}
```

### Check Ride Status — `GET /rides/{request_id}`

Request: `GET /rides/a51b763e-12ab-4e21-9c33-87654abcd123`

Use the actual ID returned by `POST /rides`.

Response (200, while waiting):
```json
{"requestId": "a51b763e-12ab-4e21-9c33-87654abcd123", "riderId": "maryam", "status": "WAITING", "matchId": null, "matchResult": null}
```

Submit the same ride with `riderId` set to `sara` before the deadline, then check again after matching.

Response (200, matched):
```json
{
  "requestId": "a51b763e-12ab-4e21-9c33-87654abcd123",
  "riderId": "maryam", "status": "MATCHED",
  "matchId": "1c43c595-552b-40c1-87c3-9aa71b6daf80",
  "matchResult": {
    "stops": [{"action": "P1", "node": "A"}, {"action": "P2", "node": "A"}, {"action": "D1", "node": "D"}, {"action": "D2", "node": "D"}],
    "path": ["A", "B", "C", "D"],
    "totalTimeSec": 180, "savingSec": 180, "score": 180,
    "riders": [
      {"riderId": "maryam", "soloTimeSec": 180, "sharedTimeSec": 180, "extraTimeSec": 0, "detourPct": 0},
      {"riderId": "sara", "soloTimeSec": 180, "sharedTimeSec": 180, "extraTimeSec": 0, "detourPct": 0}
    ]
  }
}
```

## Run Tests

```bash
python -m pytest -v
```
