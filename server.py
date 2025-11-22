import socket
import threading

# Listen on all interfaces (local and external)
HOST = '0.0.0.0'
PORT = 55551

clients = []

def broadcast(message, _client_socket):
    for client in clients:
        if client != _client_socket:
            try:
                client.send(message)
            except:
                if client in clients:
                    clients.remove(client)

def handle_client(client_socket):
    while True:
        try:
            message = client_socket.recv(4096)
            if not message:
                break
            broadcast(message, client_socket)
        except:
            if client_socket in clients:
                clients.remove(client_socket)
            client_socket.close()
            break

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"[START] Server listening on port {PORT}")
    print(f"[INFO] Ensure Port Forwarding is enabled for port {PORT} if connecting from internet.")

    while True:
        client_socket, addr = server.accept()
        print(f"[NEW CONNECTION] {addr[0]} connected.")
        
        clients.append(client_socket)
        thread = threading.Thread(target=handle_client, args=(client_socket,))
        thread.start()

if __name__ == "__main__":
    start_server()