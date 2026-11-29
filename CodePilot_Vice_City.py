	
import os
import sys
import tempfile
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from groq import Groq


# ==================================================
# GROQ API CONFIGURATION
# ==================================================

GROQ_API_KEY = input("Enter your Groq API Key: ").strip()

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

GROQ_MODEL = "openai/gpt-oss-120b"


# ==================================================
# APPLICATION CONFIGURATION
# ==================================================

APP_NAME = "CodePilot AI"

BG = "#090E25"              # deep midnight blue
PANEL = "#151B3B"           # indigo glass panels
EDITOR_BG = "#0B112B"       # dark blue editor
ACCENT = "#FF4FA3"          # Vice City neon pink
TEXT = "#F4F3FF"
MUTED = "#A4AED6"
GREEN = "#55F2CF"           # bright aqua
RED = "#FF647F"


# ==================================================
# MAIN APPLICATION
# ==================================================

class CodePilot:

    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1250x800")
        self.root.minsize(900, 600)
        self.root.configure(bg=BG)

        self.current_file = None
        self.chat_history = []

        self.setup_styles()
        self.build_ui()
        self.insert_welcome_code()

    # ==================================================
    # STYLES
    # ==================================================

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TButton",
            background=PANEL,
            foreground=TEXT,
            padding=(12, 8),
            borderwidth=1,
            relief="flat",
            font=("Arial", 9, "bold")
        )

        style.map(
            "TButton",
            background=[("pressed", "#263C68"), ("active", ACCENT)],
            foreground=[("disabled", MUTED), ("active", "#FFFFFF")]
        )

        # Dedicated neon styles for the two main actions.
        style.configure(
            "Run.TButton",
            background=ACCENT,
            foreground="#FFFFFF",
            padding=(16, 8),
            borderwidth=0,
            font=("Arial", 9, "bold")
        )
        style.map(
            "Run.TButton",
            background=[("pressed", "#D93689"), ("active", "#FF79B8")]
        )

        style.configure(
            "Send.TButton",
            background="#1D4560",
            foreground=GREEN,
            padding=(12, 9),
            borderwidth=1,
            font=("Arial", 9, "bold")
        )
        style.map(
            "Send.TButton",
            background=[("pressed", "#17364D"), ("active", "#27627A")]
        )

        style.configure(
            "ViceCity.Vertical.TScrollbar",
            background="#26345B",
            troughcolor=EDITOR_BG,
            bordercolor=EDITOR_BG,
            arrowcolor=GREEN,
            relief="flat"
        )

    # ==================================================
    # USER INTERFACE
    # ==================================================

    def build_ui(self):

        # A thin cyan/pink neon divider gives the header its Vice City glow.
        tk.Frame(self.root, bg=GREEN, height=2).pack(fill="x")

        top = tk.Frame(self.root, bg=PANEL, height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top,
            text="⚡ CODEPILOT  //  VICE CITY",
            bg=PANEL,
            fg=ACCENT,
            font=("Arial", 16, "bold")
        ).pack(side="left", padx=20)

        ttk.Button(
            top,
            text="New",
            command=self.new_file
        ).pack(side="left", padx=5, pady=8)

        ttk.Button(
            top,
            text="Open",
            command=self.open_file
        ).pack(side="left", padx=5, pady=8)

        ttk.Button(
            top,
            text="Save",
            command=self.save_file
        ).pack(side="left", padx=5, pady=8)

        ttk.Button(
            top,
            text="▶ RUN",
            command=self.run_code,
            style="Run.TButton"
        ).pack(side="right", padx=15, pady=8)

        main = tk.PanedWindow(
            self.root,
            orient=tk.HORIZONTAL,
            bg=BG,
            sashwidth=5,
            bd=0
        )

        main.pack(fill="both", expand=True, padx=10, pady=10)

        # LEFT SIDE: EDITOR

        left = tk.Frame(main, bg=PANEL)
        main.add(left, width=760)

        tk.Label(
            left,
            text="  EDITOR  /  Python",
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            font=("Arial", 10, "bold")
        ).pack(fill="x", pady=8)

        editor_frame = tk.Frame(left, bg=EDITOR_BG)
        editor_frame.pack(fill="both", expand=True, padx=5)

        self.editor = tk.Text(
            editor_frame,
            bg=EDITOR_BG,
            fg=TEXT,
            insertbackground="white",
            selectbackground="#61365F",
            font=("Consolas", 12),
            undo=True,
            wrap="none",
            padx=12,
            pady=12,
            borderwidth=0,
            tabs=4
        )

        self.editor.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            editor_frame,
            command=self.editor.yview,
            style="ViceCity.Vertical.TScrollbar"
        )

        scrollbar.pack(side="right", fill="y")
        self.editor.configure(yscrollcommand=scrollbar.set)

        # TERMINAL

        tk.Label(
            left,
            text="  TERMINAL / OUTPUT",
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            font=("Arial", 10, "bold")
        ).pack(fill="x", pady=(12, 5))

        self.output = tk.Text(
            left,
            height=10,
            bg="#070B1D",
            fg=GREEN,
            insertbackground="white",
            font=("Consolas", 10),
            padx=10,
            pady=8,
            borderwidth=0,
            state="disabled"
        )

        self.output.pack(fill="x", padx=5, pady=(0, 5))

        # RIGHT SIDE: AI ASSISTANT

        right = tk.Frame(main, bg=PANEL)
        main.add(right, width=380)

        tk.Label(
            right,
            text="  ✨ AI CODING ASSISTANT",
            bg=PANEL,
            fg=ACCENT,
            anchor="w",
            font=("Arial", 12, "bold")
        ).pack(fill="x", pady=12)

        self.chat = tk.Text(
            right,
            bg=EDITOR_BG,
            fg=TEXT,
            font=("Arial", 10),
            wrap="word",
            padx=12,
            pady=12,
            borderwidth=0,
            state="disabled"
        )

        self.chat.pack(fill="both", expand=True, padx=7)

        self.chat.tag_config("user", foreground=ACCENT)
        self.chat.tag_config("ai", foreground=GREEN, font=("Arial", 10, "bold"))
        self.chat.tag_config("error", foreground=RED)

        # AI QUICK ACTIONS

        actions = tk.Frame(right, bg=PANEL)
        actions.pack(fill="x", padx=7, pady=8)

        ttk.Button(
            actions,
            text="Explain Code",
            command=lambda: self.quick_ai(
                "Explain my code step by step."
            )
        ).pack(fill="x", pady=2)

        ttk.Button(
            actions,
            text="Find Bugs",
            command=lambda: self.quick_ai(
                "Find bugs and suggest fixes in my code."
            )
        ).pack(fill="x", pady=2)

        ttk.Button(
            actions,
            text="Improve Code",
            command=lambda: self.quick_ai(
                "Improve my code and explain the improvements."
            )
        ).pack(fill="x", pady=2)

        # MESSAGE INPUT

        self.prompt = tk.Text(
            right,
            height=4,
            bg="#18264A",
            fg=TEXT,
            insertbackground=GREEN,
            selectbackground="#61365F",
            font=("Arial", 10),
            wrap="word",
            padx=10,
            pady=8,
            borderwidth=0
        )

        self.prompt.pack(fill="x", padx=7, pady=(5, 5))

        ttk.Button(
            right,
            text="SEND TO AI  ➜",
            command=self.send_message,
            style="Send.TButton"
        ).pack(fill="x", padx=7, pady=(0, 10))

        self.status = tk.Label(
            self.root,
            text="● Ready",
            bg=BG,
            fg=GREEN,
            anchor="w",
            padx=15
        )

        self.status.pack(fill="x", pady=3)

    # ==================================================
    # EDITOR FUNCTIONS
    # ==================================================

    def insert_welcome_code(self):

        code = '''# Welcome to CodePilot AI!

def greet(name):
    return f"Hello, {name}!"

print(greet("Developer"))

# Write your Python code here.
'''

        self.editor.insert("1.0", code)

    def get_code(self):
        return self.editor.get("1.0", "end-1c")

    def new_file(self):

        if messagebox.askyesno("New file", "Create a new file?"):
            self.editor.delete("1.0", "end")
            self.current_file = None
            self.root.title(APP_NAME)

    def open_file(self):

        path = filedialog.askopenfilename(
            filetypes=[
                ("Python files", "*.py"),
                ("All files", "*.*")
            ]
        )

        if path:
            try:
                with open(path, "r", encoding="utf-8") as file:
                    code = file.read()

                self.editor.delete("1.0", "end")
                self.editor.insert("1.0", code)

                self.current_file = path

                self.root.title(
                    f"{APP_NAME} - {os.path.basename(path)}"
                )

            except OSError as error:
                messagebox.showerror("Open error", str(error))

    def save_file(self):

        path = self.current_file

        if not path:
            path = filedialog.asksaveasfilename(
                defaultextension=".py",
                filetypes=[("Python files", "*.py")]
            )

        if path:
            try:
                with open(path, "w", encoding="utf-8") as file:
                    file.write(self.get_code())

                self.current_file = path

                self.root.title(
                    f"{APP_NAME} - {os.path.basename(path)}"
                )

                self.set_status("File saved", GREEN)

            except OSError as error:
                messagebox.showerror("Save error", str(error))

    # ==================================================
    # PYTHON CODE RUNNER
    # ==================================================

    def run_code(self):

        code = self.get_code()

        self.set_output("Running Python code...\n")
        self.set_status("Running...", ACCENT)

        threading.Thread(
            target=self.execute_code,
            args=(code,),
            daemon=True
        ).start()

    def execute_code(self, code):

        try:

            with tempfile.TemporaryDirectory(
                prefix="codepilot_"
            ) as folder:

                script = os.path.join(folder, "main.py")

                with open(script, "w", encoding="utf-8") as file:
                    file.write(code)

                result = subprocess.run(
                    [sys.executable, "-I", script],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                    timeout=5
                )

                output = result.stdout

                if result.stderr:
                    output += "\nERRORS:\n" + result.stderr

                if not output:
                    output = "Program finished with no output."

                color = RED if result.returncode != 0 else GREEN

                self.root.after(
                    0,
                    lambda: self.set_output(output, color)
                )

                self.root.after(
                    0,
                    lambda: self.set_status(
                        "Execution finished", color
                    )
                )

        except subprocess.TimeoutExpired:

            self.root.after(
                0,
                lambda: self.set_output(
                    "Execution stopped: 5 second time limit reached.",
                    RED
                )
            )

        except Exception as error:

            error_message = str(error)

            self.root.after(
                0,
                lambda: self.set_output(error_message, RED)
            )

    def set_output(self, text, color=GREEN):

        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(fg=color, state="disabled")

    # ==================================================
    # AI CHAT FUNCTIONS
    # ==================================================

    def add_chat(self, sender, text):

        self.chat.configure(state="normal")

        tag = "user" if sender == "YOU" else "ai"

        self.chat.insert("end", f"\n{sender}\n", tag)
        self.chat.insert("end", text + "\n\n")

        self.chat.see("end")
        self.chat.configure(state="disabled")

    def quick_ai(self, instruction):

        self.prompt.delete("1.0", "end")
        self.prompt.insert("1.0", instruction)

        self.send_message()

    # ==================================================
    # GROQ MESSAGE SENDER
    # ==================================================

    def send_message(self):

        question = self.prompt.get(
            "1.0", "end-1c"
        ).strip()

        if not question:
            return

        if client is None:
            self.add_chat(
                "AI",
                "Groq API key is missing. Restart CodePilot "
                "and enter your Groq API key."
            )
            return

        self.prompt.delete("1.0", "end")

        self.add_chat("YOU", question)

        self.set_status("Groq AI is thinking...", ACCENT)

        code = self.get_code()

        threading.Thread(
            target=self.ask_ai,
            args=(question, code),
            daemon=True
        ).start()

    # ==================================================
    # GROQ AI ENGINE
    # ==================================================

    def ask_ai(self, question, code):

        try:

            response = client.chat.completions.create(

                model=GROQ_MODEL,

                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are CodePilot, a friendly expert "
                            "Python coding assistant. Help users "
                            "learn programming. Explain errors clearly. "
                            "Give working Python examples. "
                            "When asked to fix code, provide complete "
                            "corrected code in a Python code block. "
                            "Do not claim to have edited the user's "
                            "editor automatically."
                        )
                    },

                    {
                        "role": "user",
                        "content": (
                            f"CURRENT PYTHON CODE:\n"
                            f"```python\n{code}\n```\n\n"
                            f"USER QUESTION:\n{question}"
                        )
                    }
                ],

                temperature=0.7,
                max_tokens=4000
            )

            answer = response.choices[0].message.content

            if not answer:
                answer = "Groq returned an empty response."

            self.root.after(
                0,
                lambda: self.add_chat("AI", answer)
            )

            self.root.after(
                0,
                lambda: self.set_status("Groq AI ready", GREEN)
            )

        except Exception as error:

            error_message = str(error)

            self.root.after(
                0,
                lambda: self.add_chat(
                    "AI",
                    f"Groq API error: {error_message}"
                )
            )

            self.root.after(
                0,
                lambda: self.set_status("Groq API error", RED)
            )

    # ==================================================
    # STATUS BAR
    # ==================================================

    def set_status(self, message, color):

        self.status.configure(
            text=f"● {message}",
            fg=color
        )


# ==================================================
# START APPLICATION
# ==================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = CodePilot(root)

    root.mainloop()
