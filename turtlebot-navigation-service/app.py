import json
from pathlib import Path
import threading
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
import roslibpy

# ------------------------------------------------
# Config
# ------------------------------------------------

LOCATION_FILE = Path("locations.json")
saved_locations = []

# ------------------------------------------------
# ROSBRIDGE SETUP
# ------------------------------------------------

client = roslibpy.Ros(host='localhost', port=9090)
client.run()

goal_pub = roslibpy.Topic(client, '/nav_bridge/goal', 'std_msgs/String')

# This receives arrival notifications from nav_bridge.py
latest_result = None
result_condition = threading.Condition()

def result_callback(message):
    global latest_result
    data = json.loads(message["data"])
    with result_condition:
        latest_result = data
        result_condition.notify_all()

result_sub = roslibpy.Topic(client, '/nav_bridge/result', 'std_msgs/String')
result_sub.subscribe(result_callback)

# ------------------------------------------------
# FastAPI Setup
# ------------------------------------------------

app = FastAPI()


# ------------------------------------------------
# Data Models
# ------------------------------------------------

class NavigateRequest(BaseModel):
    x: float
    y: float
    yaw: float = 0.0

class SaveLocationRequest(BaseModel):
    location_name: str

class NavigateToLocationRequest(BaseModel):
    location_name: str


# ------------------------------------------------
# Location File Management
# ------------------------------------------------

def load_locations():
    global saved_locations
    if LOCATION_FILE.exists():
        saved_locations = json.loads(LOCATION_FILE.read_text())
    else:
        saved_locations = []

def save_locations_to_file():
    LOCATION_FILE.write_text(json.dumps(saved_locations, indent=2))


@app.on_event("startup")
def startup():
    load_locations()


# ------------------------------------------------
# Get AMCL pose through web-bridge topic
# ------------------------------------------------

amcl_pose = None
amcl_condition = threading.Condition()

def amcl_callback(message):
    global amcl_pose
    with amcl_condition:
        amcl_pose = message
        amcl_condition.notify_all()

# Subscribe to AMCL pose over rosbridge
amcl_sub = roslibpy.Topic(client, '/amcl_pose', 'geometry_msgs/PoseWithCovarianceStamped')
amcl_sub.subscribe(amcl_callback)


def get_current_pose(timeout=2.0):
    with amcl_condition:
        if amcl_pose is None:
            amcl_condition.wait(timeout=timeout)
        if amcl_pose is None:
            raise RuntimeError("No AMCL pose received yet")
        return amcl_pose


# ------------------------------------------------
# Navigation Endpoints
# ------------------------------------------------

@app.post("/navigate")
def navigate(req: NavigateRequest):
    """
    Direct navigation with x,y,yaw parameters.
    """
    global latest_result

    with result_condition:
        latest_result = None

    payload = json.dumps({
        "x": req.x,
        "y": req.y,
        "yaw": req.yaw
    })

    goal_pub.publish(roslibpy.Message({"data": payload}))

    # wait for result from nav_bridge/result
    with result_condition:
        result_condition.wait(timeout=60)
        if latest_result is None:
            return {"status": "timeout"}

        return latest_result


@app.post("/save_location")
def save_location(req: SaveLocationRequest):
    """
    Save current AMCL location as a named location in locations.json
    """
    try:
        pose_msg = get_current_pose()
    except RuntimeError as e:
        return {"error": str(e)}

    p = pose_msg["pose"]["pose"]["position"]

    location = {
        "name": req.location_name,
        "x": p["x"],
        "y": p["y"],
        "z": p["z"]
    }

    saved_locations.append(location)
    save_locations_to_file()

    return {"status": "saved", "location": location}


@app.post("/navigate_to_location")
def navigate_to_location(req: NavigateToLocationRequest):
    """
    Navigate to a named location from locations.json
    """

    global latest_result

    loc = next((l for l in saved_locations if l["name"] == req.location_name), None)
    if not loc:
        return {"error": f"Location '{req.location_name}' not found"}

    with result_condition:
        latest_result = None

    # Logging of call reception
    f = open("navi_service_log.jsonl", "a")
    json_log = json.dumps({
        "timestamp" : datetime.now().isoformat(),
        "type" : "nav_start",
        "location" : req.location_name
    })

    f.write(str(json_log) + "\n")

    payload = json.dumps({
        "x": loc["x"],
        "y": loc["y"],
        "yaw": 0.0  # You can extend locations to store yaw later
    })

    goal_pub.publish(roslibpy.Message({"data": payload}))

    # wait for arrival
    with result_condition:
        result_condition.wait(timeout=240)
        # Logging of navigation end
        f = open("navi_service_log.jsonl", "a")
        json_log = json.dumps({
            "timestamp": datetime.now().isoformat(),
            "type": "nav_end",
            "location": req.location_name
        })

        f.write(str(json_log) + "\n")

        if latest_result is None:
            return {"status": "timeout"}


@app.get("/locations")
def list_locations():
    return {"locations": saved_locations}


@app.delete("/delete_location/{name}")
def delete_location(name: str):
    global saved_locations
    new_list = [l for l in saved_locations if l["name"] != name]
    if len(new_list) == len(saved_locations):
        return {"error": f"Location '{name}' not found"}
    saved_locations = new_list
    save_locations_to_file()
    return {"status": "deleted", "name": name}


# ------------------------------------------------
# Main (uvicorn)
# ------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
