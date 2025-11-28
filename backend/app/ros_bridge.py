# app/ros_bridge.py

def start_brew(recipe):
    print("=== SEND TO ROS2 ===")
    print("Name:", recipe.name)
    print("Water:", recipe.water_amount)
    print("Pour Speed1:", recipe.pour_speed1)
    print("Circle Size1:", recipe.circle_size1)
    print("Circle Speed1:", recipe.circle_speed1)
    print("Pour Speed2:", recipe.pour_speed2)
    print("Circle Size2:", recipe.circle_size2)
    print("Circle Speed2:", recipe.circle_speed2)
    print("Pour Speed3:", recipe.pour_speed3)
    print("Circle Size3:", recipe.circle_size3)
    print("Circle Speed3:", recipe.circle_speed3)

    # TODO: 실제 ROS2 node 실행
    # ex) subprocess.run(["python3", "m0609_brew.py", str(recipe.water_amount), ...])
    # or publish to ROS2 topic

def stop_brew():
    print("[ROS] Stop brewing command sent.")
