import socket
import threading
import os

HOST = 'localhost'
PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# -----------------------------
# Determine Content-Type
# -----------------------------
def get_content_type(path):
    if path.endswith(".html"):
        return "text/html"
    elif path.endswith(".jpg") or path.endswith(".jpeg"):
        return "image/jpeg"
    elif path.endswith(".png"):
        return "image/png"
    elif path.endswith(".mp3"):
        return "audio/mpeg"
    elif path.endswith(".mp4"):
        return "video/mp4"
    else:
        return "application/octet-stream"





# -----------------------------
# Handle Each Client
# -----------------------------
def handle_client(client_socket):
    try:
        request = client_socket.recv(1024).decode()
        print(request)

        # Parse request line and headers
        request_lines = request.splitlines()
        request_line = request_lines[0]
        method, path, _ = request_line.split()
        
        # Parse Range header if present
        range_header = None
        for line in request_lines[1:]:
            if line.lower().startswith("range:"):
                range_header = line.split(":", 1)[1].strip()
                break

        if path == "/":
            path = "/static/index.html"
        elif path == "/index":
            path = "/static/index.html"
        elif path == "/about":
            path = "/static/about.html"
        elif path == "/media":
            path = "/static/media.html"
        elif not path.startswith("/static/"):
            # If requesting media files, look in static folder
            if path.endswith((".jpg", ".jpeg", ".png", ".mp3", ".mp4")):
                path = "/static" + path

        # SERVE FILES
        file_path = os.path.join(BASE_DIR, path.lstrip("/"))

        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            content_type = get_content_type(file_path)
            
            # Handle Range requests for video/audio streaming
            if range_header and range_header.startswith("bytes="):
                # Parse range (e.g., "bytes=0-1023" or "bytes=1024-")
                range_spec = range_header.replace("bytes=", "")
                range_parts = range_spec.split("-")
                start = int(range_parts[0]) if range_parts[0] else 0
                end = int(range_parts[1]) if range_parts[1] else file_size - 1
                
                # Read the requested range
                with open(file_path, "rb") as f:
                    f.seek(start)
                    body = f.read(end - start + 1)
                
                # Send 206 Partial Content response
                response_header = (
                    "HTTP/1.1 206 Partial Content\r\n"
                    f"Content-Type: {content_type}\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    f"Content-Range: bytes {start}-{end}/{file_size}\r\n"
                    "Accept-Ranges: bytes\r\n"
                    "Connection: close\r\n\r\n"
                )
            else:
                # Normal request - send entire file
                with open(file_path, "rb") as f:
                    body = f.read()
                
                response_header = (
                    "HTTP/1.1 200 OK\r\n"
                    f"Content-Type: {content_type}\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Accept-Ranges: bytes\r\n"
                    "Connection: close\r\n\r\n"
                )
        else:
            body = b"<h1>404 Not Found</h1>"
            content_type = "text/html"
            response_header = (
                "HTTP/1.1 404 Not Found\r\n"
                f"Content-Type: {content_type}\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Connection: close\r\n\r\n"
            )

        client_socket.sendall(response_header.encode() + body)

    except Exception as e:
        print("Error:", e)

    finally:
        client_socket.close()


# -----------------------------
# Start Server
# -----------------------------
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.bind((HOST, PORT))
server_socket.listen(5)

print(f"Server running at http://{HOST}:{PORT}")

while True:
    client_socket, addr = server_socket.accept()
    print("Connection from", addr)

    thread = threading.Thread(target=handle_client, args=(client_socket,))
    thread.start()
