import math
import time
import requests
import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

BACKEND_URL = "http://127.0.0.1:8000/next_mission"

def make_pose(navigator: BasicNavigator, x: float, y: float, yaw: float) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = "map"
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(x)
    pose.pose.position.y = float(y)
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose

def main():
    rclpy.init()
    navigator = BasicNavigator()
    print("[NavGuard Bridge] Waiting for Nav2 to become active...")
    navigator.waitUntilNav2Active()
    print("[NavGuard Bridge] Nav2 active! Polling backend for verified missions...")

    try:
        while rclpy.ok():
            try:
                res = requests.get(BACKEND_URL, timeout=2).json()
                if res.get("has_mission"):
                    wps = res["waypoints"]
                    print(f"[NavGuard Bridge] Executing verified mission: {[w['zone'] for w in wps]}")
                    poses = [make_pose(navigator, w["x"], w["y"], w["yaw"]) for w in wps]
                    navigator.followWaypoints(poses)

                    while not navigator.isTaskComplete():
                        feedback = navigator.getFeedback()
                        if feedback:
                            print(f"  -> Heading to waypoint {feedback.current_waypoint + 1}/{len(poses)}")
                        time.sleep(1.0)

                    result = navigator.getResult()
                    if result == TaskResult.SUCCEEDED:
                        print("[NavGuard Bridge] Mission SUCCEEDED.")
                    else:
                        print(f"[NavGuard Bridge] Mission ended with status: {result}")
            except requests.exceptions.RequestException:
                pass
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()

if __name__ == "__main__":
    main()
