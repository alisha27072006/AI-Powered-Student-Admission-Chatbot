
import socket
import threading
import json
import urllib.request
import urllib.error
import re

HOST = "127.0.0.1"
PORT = 5000

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:latest"


# ==========================================
# VERIFIED COURSE KNOWLEDGE BASE
# ==========================================

COURSES = {
    "B.Tech": [
        "Computer Science and Engineering (CSE)",
        "Electronics and Communication Engineering (ECE)",
        "Electrical and Electronics Engineering (EEE)",
        "Electronics and Instrumentation Engineering (EIE)",
        "Electronics Engineering (VLSI Design and Technology)"
    ],

    "M.Tech": [
        "Computer Science and Engineering",
        "Electronics and Communication Engineering",
        "Power Engineering and Energy Systems"
    ]
}


# ==========================================
# COURSE QUESTION DETECTION
# ==========================================

def get_course_answer(question):

    q = question.lower().strip()
    q = re.sub(r"[^a-z0-9.+ ]", " ", q)
    q = re.sub(r"\s+", " ", q)

    course_keywords = [
        "course", "courses",
        "branch", "branches",
        "program", "programs",
        "programme", "programmes",
        "degree", "degrees",
        "b.tech", "btech",
        "m.tech", "mtech",
        "specialization", "specializations",
        "engineering streams"
    ]

    # Check whether the question is course-related.
    is_course_question = any(
        keyword in q for keyword in course_keywords
    )

    # Also detect common course-list questions.
    course_phrases = [
        "what can i study",
        "what do you offer",
        "what does the university offer",
        "list the available",
        "available at silicon",
        "tell me about b tech",
        "tell me about m tech"
    ]

    if any(phrase in q for phrase in course_phrases):
        is_course_question = True

    if not is_course_question:
        return None

    # Reject courses not present in our knowledge base.
    unverified_courses = [
        "aerospace",
        "biotechnology",
        "mechanical",
        "civil engineering",
        "bba",
        "mba",
        "cyber security",
        "cybersecurity",
        "information technology",
        "law",
        "business management"
    ]

    if any(course in q for course in unverified_courses):
        return (
            "I don't have verified information about this course "
            "at Silicon University.\n\n"
            "Please check the official website:\n"
            "https://silicon.ac.in/"
        )

    # If the user asks for a particular program, show that program.
    if "b.tech" in q or "btech" in q:
        selected_programs = ["B.Tech"]

    elif "m.tech" in q or "mtech" in q:
        selected_programs = ["M.Tech"]

    else:
        selected_programs = list(COURSES.keys())

    answer = "Courses in the current chatbot knowledge base:\n\n"

    for program in selected_programs:

        answer += program + ":\n"

        for index, course in enumerate(COURSES[program], start=1):
            answer += f"{index}. {course}\n"

        answer += "\n"

    answer += (
        "Note: This is the course information currently stored "
        "in the chatbot. For the latest official offerings, visit:\n"
        "https://silicon.ac.in/"
    )

    return answer


# ==========================================
# AI SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are an AI-powered Student Admission Assistant for
Silicon University, Bhubaneswar, Odisha, India.

YOUR PURPOSE:

Help students with:
1. Admission procedures.
2. Eligibility information.
3. Application procedures.
4. Required documents.
5. Fees and scholarships.
6. Entrance examinations.
7. Hostel and campus information.
8. Placements and career guidance.

STRICT ACCURACY RULES:

1. Never invent university information.
2. Never invent courses or academic programs.
3. Never guess fees, deadlines or eligibility criteria.
4. If information is unavailable, say so clearly.
5. Direct students to https://silicon.ac.in/
   for official and updated information.
6. Understand spelling mistakes and informal language.
7. Give simple, polite and beginner-friendly answers.
8. Use numbered steps for admission procedures.
9. Keep answers concise.
10. For unrelated questions, politely guide the student
    back to admission-related topics.

IMPORTANT:
Course questions are handled by the Python knowledge base.
Do not invent, add or suggest additional courses.
"""


# ==========================================
# OLLAMA AI RESPONSE
# ==========================================

def get_ai_answer(question):

    data = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": question
            }
        ],
        "stream": False
    }

    request_data = json.dumps(data).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=request_data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:

        with urllib.request.urlopen(request, timeout=180) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        answer = result.get(
            "message", {}
        ).get("content", "").strip()

        if answer:
            return answer

        return "Sorry, the AI did not return an answer. Please try again."

    except (urllib.error.URLError, TimeoutError) as error:

        raise ConnectionError(
            "Could not connect to Ollama. Please check whether Ollama is running."
        ) from error


# ==========================================
# HANDLE TCP CLIENT
# ==========================================

def handle_client(conn, address):

    print(f"Client connected: {address}")

    try:

        with conn:

            reader = conn.makefile("r", encoding="utf-8")
            writer = conn.makefile("w", encoding="utf-8")

            with reader, writer:

                for line in reader:

                    try:

                        request = json.loads(line)
                        question = request.get("question", "")

                        if not isinstance(question, str) or not question.strip():

                            answer = "Please enter a valid question."

                        else:

                            question = question.strip()

                            print(f"\nQuestion: {question}")

                            # FIRST: Check Python knowledge base.
                            answer = get_course_answer(question)

                            if answer is not None:

                                print("COURSE KNOWLEDGE BASE USED")

                            else:

                                # SECOND: Use Ollama for other questions.
                                print("OLLAMA USED")

                                try:

                                    answer = get_ai_answer(question)

                                except (ConnectionError, OSError) as error:

                                    answer = (
                                        f"{error}\n"
                                        "Please check Ollama and try again."
                                    )

                        writer.write(
                            json.dumps({"answer": answer}) + "\n"
                        )

                        writer.flush()

                        print(f"Answer sent to {address}")

                    except json.JSONDecodeError:

                        writer.write(
                            json.dumps({
                                "answer": "Invalid request. Please try again."
                            }) + "\n"
                        )

                        writer.flush()

    except (OSError, ConnectionError) as error:

        print(f"Client connection error: {error}")

    finally:

        print(f"Client disconnected: {address}")


# ==========================================
# START TCP SERVER
# ==========================================

def start_server():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    try:

        server.bind((HOST, PORT))
        server.listen()

        print("\nAI-Powered Student Admission Chatbot")
        print(f"TCP server running at {HOST}:{PORT}")
        print(f"AI model: {MODEL}")
        print("University: Silicon University, Bhubaneswar")
        print("Waiting for clients...\n")

        while True:

            conn, address = server.accept()

            thread = threading.Thread(
                target=handle_client,
                args=(conn, address),
                daemon=True
            )

            thread.start()

    except KeyboardInterrupt:

        print("\nServer stopped.")

    except OSError as error:

        print(f"Server error: {error}")

    finally:

        server.close()


if __name__ == "__main__":
    start_server()
