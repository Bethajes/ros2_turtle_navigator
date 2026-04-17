#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import math

class SquareNavigator(Node):
    """
    Moves the turtle in a perfect square pattern.
    Demonstrates timed state machine control in ROS 2.
    """

    def __init__(self):
        super().__init__('square_navigator')
        
        # Publisher to control turtle velocity
        self.publisher = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        
        # State tracking
        self.state = 'FORWARD'  # FORWARD, TURN
        self.state_start_time = self.get_clock().now()
        
        # Parameters (tunable)
        self.forward_duration = 2.0   # seconds to move straight
        self.turn_duration = 1.57     # seconds for 90° turn (π/2 ≈ 1.57)
        self.linear_speed = 2.0       # units/sec
        self.angular_speed = 1.0      # rad/sec (π/2 rad ÷ 1.57 sec ≈ 1.0 rad/sec)
        
        # Control loop at 20Hz (smooth)
        self.timer = self.create_timer(0.05, self.control_loop)
        
        self.get_logger().info('Square Navigator Started! Drawing a square...')

    def control_loop(self):
        """State machine controlling forward and turn phases."""
        current_time = self.get_clock().now()
        elapsed = (current_time - self.state_start_time).nanoseconds / 1e9
        
        msg = Twist()
        
        if self.state == 'FORWARD':
            if elapsed < self.forward_duration:
                # Move straight
                msg.linear.x = self.linear_speed
                msg.angular.z = 0.0
            else:
                # Transition to turn
                self.state = 'TURN'
                self.state_start_time = current_time
                self.get_logger().info('Corner reached → Turning 90°')
                
        elif self.state == 'TURN':
            if elapsed < self.turn_duration:
                # Rotate in place
                msg.linear.x = 0.0
                msg.angular.z = self.angular_speed
            else:
                # Transition back to forward
                self.state = 'FORWARD'
                self.state_start_time = current_time
                self.get_logger().info('Turn complete → Moving forward')
        
        self.publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = SquareNavigator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('Square Navigator stopped by user')
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()