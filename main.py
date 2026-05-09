from hunter import Hunter
from controller_api import Controller_Api
import time

if __name__ == "__main__":
    hunter = Hunter()
    hunter.connect()

    cont = Controller_Api()

    try:
        while True:
            cont.poll()
            time.sleep(0.01)

    except KeyboardInterrupt:
        cont.destroy()
