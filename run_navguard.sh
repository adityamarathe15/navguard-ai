#!/bin/bash
export TURTLEBOT3_MODEL=waffle
export NVIDIA_API_KEY="nvapi-YOUR_ACTUAL_KEY"

source /opt/ros/humble/setup.bash
source ~/amr-copilot/ros2_ws/install/setup.bash

echo "[1/4] Starting Gazebo simulation..."
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py &
PID_GAZEBO=$!
sleep 6

echo "[2/4] Starting Nav2 & RViz2..."
ros2 launch turtlebot3_navigation2 navigation2.launch.py use_sim_time:=True map:=/opt/ros/humble/share/turtlebot3_navigation2/map/map.yaml &
PID_NAV2=$!
sleep 6

echo "[3/4] Starting FastAPI AI Backend..."
cd ~/amr-copilot/backend
uvicorn main:app --host 127.0.0.1 --port 8000 &
PID_API=$!
sleep 2

echo "[4/4] Starting NavGuard ROS 2 Bridge..."
ros2 run navguard_amr nav2_bridge &
PID_BRIDGE=$!

echo "=== All systems running! Press Ctrl+C once to stop everything. ==="
trap "kill $PID_GAZEBO $PID_NAV2 $PID_API $PID_BRIDGE 2>/dev/null; exit" SIGINT SIGTERM
wait
