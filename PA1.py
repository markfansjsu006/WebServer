import socket
import signal 
import time
import threading
import sys

PACKET_SIZE = 1024
PORT = int(sys.argv[1])

def shutdown_server(signum, frame):
    print("Shutting down/closing server...")
    s.close()
    sys.exit(1)

#Function to generate HTTP response headers based on their protocol version and response code
def generate_header(status_code, file_type, content):
    header = ''
    current_time = time.strftime("%a, %d %b %Y %T", time.localtime()) #Get the current timestamp (date-headers)
    
    #Catch and support the status code 400, 404, 403 and 200
    if status_code == 400:
        header += 'HTTP/1.1 400 Bad Request\n'
    elif status_code == 403:
        header += 'HTTP/1.0 403 Forbidden\n'
    elif status_code == 404:
        header += 'HTTP/1.0 404 Not Found\n'
    elif status_code == 200:
        header += 'HTTP/1.0 200 OK\n'
    header += 'Date: ' + current_time + '\n'
    header += "Server: Python Visual Studio\n"
    header += 'Content-Length: ' + str(len(content)) + '\n'
    header += 'Connection: close\n'

    if file_type in ['jpg', 'gif', 'png', 'bmp']:
        header += 'Content-Type: image/' + file_type + '\n'
    else: 
        header += 'Content-Type: text/' + file_type + '\n'
    #header += 'Content-Type: ' + file_type + '\n'
    return header

#Function for threading running client connection, parsing HTTP request
#and catch exceptions for errors. 
def running_client(conn_socket):
    try:
        message = conn_socket.recv(PACKET_SIZE).decode()
        
        if not message: 
            print("No message received, closing connection...")
            conn_socket.close()
            return
        try: 
            command = message.split(' ')
            request_type = command[0] 
            file_type = command[1]
            http_type = command[2].split('/')[1][:3]
        except Exception as e: 
            print("HTTP 400 Bad Request")
            response_header = generate_header(400, '', '')
            #print(response_header)
            conn_socket.send(response_header.encode())
            print("Command line should receive GET /index.html HTTP/1.0. Closing socket...")
            conn_socket.close() 
            return 
            
        #Looking for GET request, ensuring well-formed request
        if request_type == 'GET':
            try: #Determine if the file exists
                if file_type == '/':
                    file_type = '/index.html'
                file = file_type.split('.')[1] #Get the file format
                print("FileType of file:", file)
            except Exception as e:
                print("Error getting filetype file")
                conn_socket.close()
                return
            if http_type == '1.0': #Support HTTP/1.0 version
                file_path = "webserver_files" + file_type 
                print("Searching filepath:", file_path)

                #Check the file has an HTML or txt format. 
                if file == 'html' or file == 'txt':
                    try:
                        read_file = open(file_path, 'r')
                        response_data = read_file.read()
                        read_file.close()
                        response_code = 200
                        response_header = generate_header(response_code, file, response_data)
                    except PermissionError:
                        print("HTML/txt Permission Denied")
                        response_code = 403
                        response_header = generate_header(response_code, file, '')
                    except Exception as e:
                        print("File not found, response code 404")
                        print(e)
                        response_code = 404
                        response_header = generate_header(response_code, file, '')
                    if response_code == 200:
                        #print(response_header + response_data)
                        conn_socket.send(response_header.encode() + response_data.encode())
                    else:
                        #print(response_header)
                        conn_socket.send(response_header.encode())
                elif file == 'jpg' or file == 'png' or file == 'gif' or file == 'bmp':
                    try:
                        read_file = open(file_path, 'rb')
                        response_data = read_file.read()
                        read_file.close()
                        response_code = 200
                        response_header = generate_header(response_code, file, response_data)
                    except PermissionError:
                        print("Image Permission Denied")
                        response_code = 403
                        response_header = generate_header(response_code, file, '')
                    except Exception as e:
                        print("Image not found, response code 404")
                        print(e)
                        response_code = 404
                        response_header = generate_header(response_code, file, '')
                    
                    if response_code == 200:
                        #print(response_header + response_data)
                        conn_socket.send(response_header.encode())
                        conn_socket.send(response_data)
                    else:
                        #print(response_header)
                        conn_socket.send(response_header.encode())
                else: 
                    print("Invalid requested file format:", file)
                    response_header = generate_header(400, file, '')
                    conn_socket.send(response_header.encode())
            else:
                print("No HTTP version found.")
                response_header = generate_header(400, file, '')
                conn_socket.send(response_header.encode())
        else: 
            print("Error: HTTP request not recognized")
            response_header = generate_header(400, '', '')
            conn_socket.send(response_header.encode())

    except socket.timeout:
        print("Socket connection timeout, closing client socket...")
        return
    print("Closing socket...")
    conn_socket.close()

#Set up ctrl+c command by interruption
signal.signal(signal.SIGINT, shutdown_server)

#Create the socket object
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

#Make socket address reusable.
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

try:
    #host_ip = socket.gethostbyname('www.google.com')
    s.bind(('', PORT))
    print("Socket binded to", PORT)
except socket.gaierror:
    print("ERROR: could not bind.")
    s.close()
    sys.exit()

#Have the socket listen up to 5 connections. 
s.listen(5)
print("Socket is listening for connections, ctrl+c and refresh localhost in terminal to close server")

while True:
    print('Running main loop')
    conn, address = s.accept() #Accept new connection from an incoming client
    print('Got connection from', address)
    print()
    threading.Thread(target=running_client, args=(conn,)).start() #Create new threal with client request