# DRIP COFFEE MAKER

This is a **full-stack drip coffee maker system**, consisting of a Doosan robot arm(M0609), ROS2, backend, and frontend.
Based on the recipe entered by the barista, the backend manages the recipe, and via ROS2, the actual robot controls the drip pot to brew the coffee.

---

## Intro

This project consists of the following components:

- **Frontend (React + Vite)**
    - UI for browsers/iPads
    - Bean/recipe management, brewing start, status monitoring

- **Backend (Python API server)**
    - Bean/recipe storage using SQLite (`coffee.db`)
    - Integration with the ROS2 bridge module to provide endpoints such as `/brew/start` and `/brew/status`

- **ROS2 (Humble)**
    - Controlling the drip robot (Doosan M0609 + other actuators)
    - Receive backend commands from `ros_bridge.py` and execute actual robot movements
    - Configure robot movement sequences such as the recipe manager node and tilting node
---

## How to get started

### Setup environment

**Recommended OS**

- Ubuntu 22.04 (ROS2 Humble)
- Python ^3.10
- Node.js ^18.x

**Essential packages**

```bash
# common
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip

# ROS2 (Humble)
# https://docs.ros.org/en/humble/Installation.html

# ROS build tool
sudo apt install -y build-essential cmake python3-colcon-common-extensions python3-vcstool
```

### Clon repo

```bash
git clone https://github.com/Rokey-C1/drip_coffee_maker.git
cd drip_coffee_maker
```

### Backend

1. Install dependencies

    ```bash
    cd backend
    pip install -r requirements.txt
    ```

2. Run server
    ```bash
    uvicorn app.main:app --reload
    ```

### Frontend

1. Install dependencies
    ```bash
    cd frontend
    npm install
    ```

2. Run localhost
    ```bash
    npm run dev
    ```

3. Hosting server on the same Wi-Fi
    ```bash
    npm run host
    ```

### ROS2

1. Install dependency

    ```bash
    cd ros2_ws
    mkdir -p src
    vcs import src < ros2_ws.repos
    ```

2. Build

    ```bash
    cd ros2_ws
    colcon build
    source install/setup.bash
    ```

3. Connenct to robot

    ```bash
    # virtual mode
    ros2 launch  dsr_bringup2 dsr_bringup2_rviz.launch.py mode:=virtual host:=127.0.0.1 port:=12345 model:=m0609
    
    # real mode
    ros2 launch  dsr_bringup2 dsr_bringup2_rviz.launch.py mode:=real  host:=192.168.1.100 port:=12345 model:=m0609
    ```

4. Run simple test

    ```bash
    ros2 run baro_utils go_home # Move to default pose
    ros2 run baro_utils gripper_node # Repeat open and close gripper 3 times
    ```

5. Run recipe manager

    ```bash
    ros2 run baro_bringup recipe_manager
    ```