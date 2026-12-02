
import socket
import threading
import json
import tkinter as tk
from tkinter import scrolledtext

HOST = "127.0.0.1"
PORT = 5000


class StudentChatbot:
    def __init__(self, root):
        self.root = root
        self.root.title("AI-Powered Student Admission Chatbot")
        self.root.geometry("750x600")
        self.root.minsize(500, 400)

        self.sock = None
        self.reader = None
        self.writer = None
        self.connected = False
        self.busy = False

        title = tk.Label(
            root,
            text="AI-Powered Student Admission Chatbot",
            font=("Arial", 16, "bold"),
            pady=12
        )
        title.pack(fill=tk.X)

        self.chat_area = scrolledtext.ScrolledText(
            root,
            wrap=tk.WORD,
            font=("Arial", 11),
            state=tk.DISABLED
        )
        self.chat_area.pack(
            padx=12,
            pady=10,
            fill=tk.BOTH,
            expand=True
        )

        input_frame = tk.Frame(root)
        input_frame.pack(fill=tk.X, padx=12, pady=12)

        self.question_entry = tk.Entry(
            input_frame,
            font=("Arial", 12)
        )
        self.question_entry.pack(
            side=tk.LEFT,
            fill=tk.X,
            expand=True,
            padx=(0, 10),
            ipady=7
        )
        self.question_entry.bind("<Return>", self.send_question)

        self.send_button = tk.Button(
            input_frame,
            text="Send",
            font=("Arial", 11, "bold"),
            width=10,
            command=self.send_question
        )
        self.send_button.pack(side=tk.RIGHT, ipady=4)

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

        self.add_message(
            "System",
            "Welcome! Ask me about admissions, courses, eligibility, "
            "application steps, documents, fees, or scholarships."
        )

        self.connect_to_server()

    def add_message(self, sender, message):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(
            tk.END,
            f"{sender}: {message}\n\n"
        )
        self.chat_area.see(tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def connect_to_server(self):
        try:
            self.sock = socket.create_connection(
                (HOST, PORT),
                timeout=5
            )
            self.sock.settimeout(None)

            self.reader = self.sock.makefile(
                "r",
                encoding="utf-8"
            )
            self.writer = self.sock.makefile(
                "w",
                encoding="utf-8"
            )

            self.connected = True
            self.add_message(
                "System",
                "Connected! The AI admission assistant is ready."
            )
            self.question_entry.focus_set()

        except OSError as error:
            self.connected = False
            self.add_message(
                "System",
                f"Could not connect to the server: {error}\n"
                "Start server.py first, then restart client.py."
            )

    def send_question(self, event=None):
        if self.busy:
            return

        question = self.question_entry.get().strip()

        if not question:
            return

        if not self.connected:
            self.add_message(
                "System",
                "The server is disconnected. Restart server.py "
                "and then restart client.py."
            )
            return

        self.question_entry.delete(0, tk.END)
        self.add_message("You", question)

        self.busy = True
        self.send_button.config(state=tk.DISABLED)
        self.question_entry.config(state=tk.DISABLED)

        threading.Thread(
            target=self.communicate_with_server,
            args=(question,),
            daemon=True
        ).start()

    def communicate_with_server(self, question):
        try:
            request = json.dumps({"question": question})
            self.writer.write(request + "\n")
            self.writer.flush()

            response_line = self.reader.readline()

            if not response_line:
                raise ConnectionError(
                    "The server closed the connection."
                )

            response = json.loads(response_line)
            answer = response.get(
                "answer",
                "Sorry, no answer was received."
            )

            self.root.after(
                0,
                lambda reply=answer: self.add_message("AI Assistant", reply)
            )

        except (OSError, ValueError, ConnectionError) as error:
            self.connected = False
            message = str(error)

            self.root.after(
                0,
                lambda msg=message: self.add_message(
                    "System",
                    f"Communication error: {msg}"
                )
            )

        finally:
            self.root.after(0, self.finish_request)

    def finish_request(self):
        self.busy = False

        try:
            self.question_entry.config(state=tk.NORMAL)
            self.send_button.config(state=tk.NORMAL)
            self.question_entry.focus_set()
        except tk.TclError:
            pass

    def close_app(self):
        self.connected = False

        try:
            if self.sock is not None:
                self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        try:
            if self.reader is not None:
                self.reader.close()
        except OSError:
            pass

        try:
            if self.writer is not None:
                self.writer.close()
        except OSError:
            pass

        try:
            if self.sock is not None:
                self.sock.close()
        except OSError:
            pass

        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = StudentChatbot(root)
    root.mainloop()
