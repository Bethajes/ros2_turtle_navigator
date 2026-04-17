#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
import sys
import select
import termios
import tty

class SafeTeleop(Node):
    """
    Keyboard teleoperation with boundary safety.
    Turtle automatically stops before hitting walls.
    """

    def __init__(self):
        super().__init__('safe_teleop')
        
        # Publisher and Subscriber
        self.publisher = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.subscription = self.create_subscription(Pose, '/turtle1/pose', self.pose_callback, 10)
        
        # Current turtle state
        self.current_pose = Pose()
        self.boundary_min = 1.0
        self.boundary_max = 10.0  # turtlesim default window is 11x11
        
        # Control loop
        self.timer = self.create_timer(0.1, self.keyboard_loop)
        
        # Keyboard settings
        self.settings = termios.tcgetattr(sys.stdin)
        
        self.get_logger().info('Safe Teleop Started!')
        self.print_instructions()

    def print_instructions(self):
        print("\n" + "="*50)
        print("🎮 SAFE TELEOP CONTROLS")
        print("="*50)
        print("  W / ↑  : Forward")
        print("  S / ↓  : Backward")
        print("  A / ←  : Turn Left")
        print("  D / →  : Turn Right")
        print("  SPACE  : Emergency Stop")
        print("  Q      : Quit")
        print("\n🛡️  Safety: Auto-stops at boundaries (1.0 to 10.0)")
        print("="*50 + "\n")

    def pose_callback(self, msg):
        """Track turtle's current position."""
        self.current_pose = msg

    def get_key(self):
        """Non-blocking keyboard input capture."""
        tty.setraw(sys.stdin.fileno())
        rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
        if rlist:
            key = sys.stdin.read(1)
        else:
            key = ''
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
        return key

    def check_boundary(self, linear_vel):
        """Prevent movement that would cross boundaries."""
        future_x = self.current_pose.x + linear_vel * 0.1 * math.cos(self.current_pose.theta)
        future_y = self.current_pose.y + linear_vel * 0.1 * math.sin(self.current_pose.theta)
        
        if future_x < self.boundary_min or future_x > self.boundary_max:
            self.get_logger().warn(f'⚠️  X boundary reached! ({future_x:.2f})')
            return 0.0
        if future_y < self.boundary_min or future_y > self.boundary_max:
            self.get_logger().warn(f'⚠️  Y boundary reached! ({future_y:.2f})')
            return 0.0
        return linear_vel

    def keyboard_loop(self):
        """Process keyboard input and publish safe velocities."""
        key = self.get_key()
        msg = Twist()
        
        # Speed settings
        linear_speed = 2.0
        angular_speed = 2.0
        
        if key == 'w':  # Forward
            linear = self.check_boundary(linear_speed)
            msg.linear.x = linear
        elif key == 's':  # Backward
            linear = self.check_boundary(-linear_speed)
            msg.linear.x = linear
        elif key == 'a':  # Left
            msg.angular.z = angular_speed
        elif key == 'd':  # Right
            msg.angular.z = -angular_speed
        elif key == ' ':  # Emergency stop
            msg.linear.x = 0.0
            msg.angular.z = 0.0
            self.get_logger().info('🛑 EMERGENCY STOP')
        elif key == 'q':  # Quit
            self.get_logger().info('Quitting...')
            raise KeyboardInterrupt
        
        self.publisher.publish(msg)

    def __del__(self):
        """Restore terminal settings on exit."""
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)

def main(args=None):
    import math  # Required for boundary calculation
    rclpy.init(args=args)
    node = SafeTeleop()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # Stop the turtle
        stop_msg = Twist()
        node.publisher.publish(stop_msg)
        node.destroy_node()
        rclpy.shutdown()
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, node.settings)

if __name__ == '__main__':
    main()