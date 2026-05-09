from pydualsense import pydualsense
import sys
from board import SCL, SDA
import busio
from adafruit_pca9685 import PCA9685
from adafruit_motor import motor

MOTOR_M1_IN1 = 15  # Define the positive pole of M1
MOTOR_M1_IN2 = 14  # Define the negative pole of M1
MOTOR_M2_IN1 = 12  # Define the positive pole of M2
MOTOR_M2_IN2 = 13  # Define the negative pole of M2
MOTOR_M3_IN1 = 11  # Define the positive pole of M3
MOTOR_M3_IN2 = 10  # Define the negative pole of M3
MOTOR_M4_IN1 = 8  # Define the positive pole of M4
MOTOR_M4_IN2 = 9  # Define the negative pole of M4


class Controller_Api:
    def __init__(self):
        self.ds = pydualsense()

        try:
            self.ds.init()
        except Exception as e:
            print(f"Something failed: {e}")
            sys.exit(1)

        self.i2c = busio.I2C(SCL, SDA)
        self.pwm_motor = PCA9685(self.i2c, address=0x5F)
        self.pwm_motor.frequency = 50
        self.m_fl = motor.DCMotor(
            self.pwm_motor.channels[MOTOR_M1_IN1], self.pwm_motor.channels[MOTOR_M1_IN2]
        )
        self.m_fl.decay_mode = motor.SLOW_DECAY
        self.m_bl = motor.DCMotor(
            self.pwm_motor.channels[MOTOR_M2_IN1], self.pwm_motor.channels[MOTOR_M2_IN2]
        )
        self.m_bl.decay_mode = motor.SLOW_DECAY
        self.m_br = motor.DCMotor(
            self.pwm_motor.channels[MOTOR_M3_IN1], self.pwm_motor.channels[MOTOR_M3_IN2]
        )
        self.m_br.decay_mode = motor.SLOW_DECAY
        self.m_fr = motor.DCMotor(
            self.pwm_motor.channels[MOTOR_M4_IN1], self.pwm_motor.channels[MOTOR_M4_IN2]
        )
        self.m_fr.decay_mode = motor.SLOW_DECAY

    def poll(self):
        throttle = (self.ds.state.L2_value - self.ds.state.R2_value) / 2
        strafe = self.ds.state.LX
        rotate = (self.ds.state.L1 - self.ds.state.R1) * 127

        self._drive(throttle, strafe, rotate)

    def _stop_all(self):
        self.m_fl.throttle = 0
        self.m_fr.throttle = 0
        self.m_bl.throttle = 0
        self.m_br.throttle = 0

    def _normalize_input(self, value) -> float:
        deadzone_min = -10
        deadzone_max = 10

        if value is None:
            return 0.0

        if deadzone_min <= value <= deadzone_max:
            return 0.0

        if value < deadzone_min:
            return (value - deadzone_min) / float(abs(-128 - deadzone_min))

        if value > deadzone_max:
            return (value - deadzone_max) / float(127 - deadzone_max)

        return 0.0

    def _drive(self, throttle_sp, strafe_sp, rotate_sp, input_scale=1):
        fwd = self._normalize_input(throttle_sp)
        strafe = self._normalize_input(strafe_sp)
        rotate = self._normalize_input(rotate_sp)

        if fwd == 0 and strafe == 0 and rotate == 0:
            self._stop_all()
            return

        fwd = fwd * input_scale
        strafe = strafe * input_scale
        rotate = rotate * input_scale

        m_fl = fwd + strafe + rotate
        m_fr = fwd - strafe - rotate
        m_bl = fwd - strafe + rotate
        m_br = fwd + strafe - rotate

        max_pwr = max(abs(m_fl), abs(m_fr), abs(m_bl), abs(m_br))

        if max_pwr > 1.0:
            m_fl /= max_pwr
            m_fr /= max_pwr
            m_bl /= max_pwr
            m_br /= max_pwr

        self.m_fl.throttle = m_fl
        self.m_fr.throttle = m_fr
        self.m_bl.throttle = m_bl
        self.m_br.throttle = m_br

    def destroy(self):
        self._stop_all()
        self.pwm_motor.deinit()
