import socket
import threading
import time
import os
import sys
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from datetime import datetime
from colorama import init, Fore, Style
import getpass

# Setup for Windows inputs
if os.name == 'nt':
    import msvcrt
else:
    import select

init(autoreset=True)

# --- CONFIG ---
MESSAGE_LIFETIME = 60  # Seconds before message vanishes
SERVER_PORT = 55551
# --------------

messages_buffer = []
input_buffer = ""
lock = threading.Lock()
running = True

def get_masked_input(prompt_text):
    print(prompt_text, end='', flush=True)
    password = ""
    
    if os.name == 'nt':  # Windows
        while True:
            ch = msvcrt.getch()
            if ch == b'\r':  # Enter
                print('')
                break
            elif ch == b'\x08':  # Backspace
                if len(password) > 0:
                    password = password[:-1]
                    sys.stdout.write('\b \b')
                    sys.stdout.flush()
            else:
                try:
                    char_decoded = ch.decode('cp852')
                    password += char_decoded
                    sys.stdout.write('*')
                    sys.stdout.flush()
                except:
                    pass
    else:  # Linux / Mac
        # On Unix, getpass is safer and standard. 
        # Simulating asterisks on raw Unix terminal is risky for stability.
        # Standard getpass hides input completely (no asterisks), which is secure.
        password = getpass.getpass(prompt="")
    
    return password

def generate_key(password):
    salt = b'secure_chat_salt' 
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def draw_interface():
    global input_buffer
    with lock:
        clear_screen()
        print(f"{Style.BRIGHT}{Fore.CYAN}--- WORLDWIDE SECURE TERMINAL (AES-256) ---{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Messages vanish after {MESSAGE_LIFETIME} seconds.{Style.RESET_ALL}\n")

        now = time.time()
        active_messages = [m for m in messages_buffer if now - m[0] < MESSAGE_LIFETIME]
        
        if len(active_messages) != len(messages_buffer):
            messages_buffer[:] = active_messages

        for timestamp, author, text, is_me in active_messages:
            time_str = datetime.fromtimestamp(timestamp).strftime('%H:%M:%S')
            if is_me:
                padding = " " * (50 - len(text) if len(text) < 50 else 0)
                print(f"{padding}{Fore.GREEN}{text} {Style.DIM}[{time_str}]{Style.RESET_ALL}")
            else:
                print(f"{Fore.BLUE}[{author}]: {text} {Style.DIM}({time_str}){Style.RESET_ALL}")

        print(f"\n{'-'*60}")
        sys.stdout.write(f"{Fore.MAGENTA}You: {input_buffer}{Style.RESET_ALL}")
        sys.stdout.flush()

def maintenance_loop():
    while running:
        time.sleep(1)
        now = time.time()
        needs_redraw = False
        with lock:
            for m in messages_buffer:
                if now - m[0] >= MESSAGE_LIFETIME:
                    needs_redraw = True
                    break
        if needs_redraw:
            draw_interface()

def receive_messages(client_socket, cipher):
    global running
    while running:
        try:
            data = client_socket.recv(4096)
            if not data: break
            try:
                decrypted = cipher.decrypt(data).decode('utf-8')
                parts = decrypted.split(": ", 1)
                if len(parts) == 2:
                    sender, content = parts
                    with lock:
                        messages_buffer.append((time.time(), sender, content, False))
                    draw_interface()
            except: pass
        except:
            running = False
            break

def input_loop(client_socket, cipher, nickname):
    global input_buffer, running
    
    while running:
        if os.name == 'nt':
            if msvcrt.kbhit():
                char = msvcrt.getch()
                if char == b'\r':
                    with lock:
                        msg = input_buffer
                        input_buffer = ""
                    if msg.strip():
                        send_message(client_socket, cipher, nickname, msg)
                    draw_interface()
                elif char == b'\x08':
                    with lock: input_buffer = input_buffer[:-1]
                    draw_interface()
                else:
                    try:
                        with lock: input_buffer += char.decode('cp852')
                        draw_interface()
                    except: pass
            else:
                time.sleep(0.05)
        else:
            i, o, e = select.select([sys.stdin], [], [], 1)
            if (i):
                msg = sys.stdin.readline().strip()
                if msg:
                    send_message(client_socket, cipher, nickname, msg)
                draw_interface()

def send_message(sock, cipher, nick, text):
    full_msg = f"{nick}: {text}"
    encrypted = cipher.encrypt(full_msg.encode('utf-8'))
    sock.send(encrypted)
    with lock:
        messages_buffer.append((time.time(), "Me", text, True))
    draw_interface()

def main():
    global running
    clear_screen()
    print(f"{Fore.CYAN}--- SECURE CONNECTION SETUP ---{Style.RESET_ALL}")
    
    #Get Server IP 
    server_ip = get_masked_input(f"Enter Server IP (e.g. 84.21.x.x, not local ip): ")
    if not server_ip: server_ip = '127.0.0.1' # Default backup
    
    nickname = input("Enter your Nickname: ")[:20]
    
    password = get_masked_input("Enter Shared Password: ")
    
    print(f"\n{Fore.YELLOW}Generating encryption keys...{Style.RESET_ALL}")
    key = generate_key(password)
    cipher = Fernet(key)

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((server_ip, SERVER_PORT))
    except Exception as e:
        print(f"\n{Fore.RED}Connection failed to {server_ip}:{SERVER_PORT}{Style.RESET_ALL}")
        print(f"Error: {e}")
        return

    threading.Thread(target=receive_messages, args=(client, cipher), daemon=True).start()
    threading.Thread(target=maintenance_loop, daemon=True).start()

    draw_interface()
    try:
        input_loop(client, cipher, nickname)
    except KeyboardInterrupt:
        running = False
        client.close()

if __name__ == "__main__":
    main()