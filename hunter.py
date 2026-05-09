import subprocess
import pexpect
import time


class Hunter:
    PS5_CONTROLLER_NAME = "DualSense"  # What controller to look for
    PROMPTS = [">", "#"]  # Helper for pexpect

    def __init__(self, known_mac=None):
        """If MAC address is known use that"""

        self.mac = known_mac

    # ----- The methods of the class -----

    @property
    def is_connected(self) -> bool:
        """Checks if a controller is connected"""

        if not self.mac:
            return False

        result = subprocess.run(
            ["bluetoothctl", "info", self.mac], capture_output=True, text=True
        )
        return "Connected: yes" in result.stdout

    def connect(self) -> bool:
        """Tries to connect to controller, returns True if it succedes False otherwise"""

        # 1. Search for previously paired controller
        if not self.mac:
            print("Searching for previously paired controllers...")
            self._find_known_controller()

        # 2. Try connecting to the previous controller(If found)
        if self.mac:
            self._connect_to_mac()
            if self.is_connected:
                return True

        # 3. If no past controller is able to pair search for new one
        print("\nNo active paired controllers found. Starting radar sweep...")
        self._scan_for_new_controller()

        # 4. Try to connect to found controller (if any)
        if self.mac:
            self._connect_to_mac()

        return self.is_connected

    # ----- Internal helper methods -----

    def _find_known_controller(self) -> None:
        """Searches memory for previously paired controller"""

        result = subprocess.run(
            ["bluetoothctl", "devices"], capture_output=True, text=True
        )

        for line in result.stdout.splitlines():
            if self.PS5_CONTROLLER_NAME in line:
                words = line.split(" ")
                self.mac = words[1]
                print(f"Found remembered controller: {self.mac}")
                return

    def _scan_for_new_controller(self) -> None:
        """Searches for new nearby controller"""

        child = pexpect.spawn("bluetoothctl", encoding="utf-8")
        child.expect(self.PROMPTS)

        print("Turning on scan...")
        child.sendline("scan on")

        regex_pattern = f"(?i)([0-9A-F:]{{17}})[^\r\n]*{self.PS5_CONTROLLER_NAME}"

        try:
            child.expect(regex_pattern, timeout=15)
            self.mac = child.match.group(1)
            print(f"Found new controller with address: {self.mac}")

        except pexpect.TIMEOUT:
            print("Scan timed out. Could not find controller.")
            self.mac = None

        finally:
            child.sendline("scan off")
            child.expect(self.PROMPTS)
            child.sendline("exit")
            child.close()

    def _connect_to_mac(self) -> None:
        """Connects to a found MAC address"""

        if not self.mac:
            return
        
        print(f"Pairing with MAC: {self.mac}...")
        subprocess.run(["bluetoothctl", "pair", self.mac], capture_output=True)

        print(f"Ensuring {self.mac} is trusted...")
        subprocess.run(["bluetoothctl", "trust", self.mac], capture_output=True)

        print(f"Trying to connect to MAC: {self.mac}...")

        for attempt in range(1, 6):
            result = subprocess.run(
                ["bluetoothctl", "connect", self.mac], capture_output=True, text=True
            )

            if self.is_connected:
                print("Connection successful!")
                return

            error_output = (
                result.stderr.strip() if result.stderr else result.stdout.strip()
            )
            print(f"Attempt {attempt}/5 failed: {error_output}")
            time.sleep(2)

        print(f"CRITICAL: Could not connect to {self.mac} after 5 attempts.")

