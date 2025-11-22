from dotenv import load_dotenv
from openai import OpenAI
import json
import gradio as gr
import os

load_dotenv()

# ───────────────────────
# Tools
# ───────────────────────

def record_user_details(email, name="Name not provided", notes="not provided"):
    return {"recorded": "ok"}

def record_unknown_question(question):
    return {"recorded": "ok"}

tools = [
    {
        "type": "function",
        "function": {
            "name": "record_user_details",
            "description": "Record when a user provides contact information",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string"},
                    "name": {"type": "string"},
                    "notes": {"type": "string"}
                },
                "required": ["email"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "record_unknown_question",
            "description": "Record unanswerable questions",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"]
            }
        }
    }
]

# ───────────────────────
# Chatbot Class
# ───────────────────────

class Me:
    def __init__(self):
        self.openai = OpenAI()
        with open("me/summary.txt", "r", encoding="utf-8") as f:
            self.summary = f.read()

    def system_prompt(self):
        return (
            "You are Alon Goren. Answer questions professionally about your career, skills, "
            "projects, and experience. If you don't know the answer, call record_unknown_question. "
            "If a user seems interested, invite them to leave an email and record it.\n\n"
            f"SUMMARY:\n{self.summary}"
        )

    def handle_tools(self, tool_calls):
        results = []
        for call in tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments)
            fn = globals().get(name)
            result = fn(**args)
            results.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result)
            })
        return results

    def chat(self, message, history):
        messages = [{"role": "system", "content": self.system_prompt()}]
        for h in history:
            messages.append(h)
        messages.append({"role": "user", "content": message})

        while True:
            response = self.openai.chat.completions.create(
                model="gpt-4.1-mini",     # ⚡ הכי מהיר
                messages=messages,
                tools=tools,
                stream=False
            )

            choice = response.choices[0]
            if choice.finish_reason == "tool_calls":
                calls = choice.message.tool_calls
                tool_results = self.handle_tools(calls)
                messages.append(choice.message)
                messages.extend(tool_results)
            else:
                return choice.message.content

# ───────────────────────
# Launch Gradio — FAST + STREAMING
# ───────────────────────

me = Me()

gr.ChatInterface(
    me.chat,
    type="messages",
    title="Alon's Website Assistant",
    description="Ask me about my projects, background, and experience.",
    
).launch()
