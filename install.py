import sys
import subprocess
import platform

packages = ["cryptography", "colorama", "requests", "pynacl"]

print(f"Detected OS: {platform.system()}")
print("Checking Python version...")

if sys.version_info < (3,8):
    print("Python 3.8+ is required. Please install a newer version.")
    sys.exit(1)

for pkg in packages:
    print(f"Installing {pkg}...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

print("\nAll packages installed successfully!")

print("\nNext steps:")
print("1. Start the server: python3 server.py if you want to be a host")
print("2. Start the client: python3 client.py")

