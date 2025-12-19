"""
AI Helper - Converts natural language to structured data
"""
import os
import json
import google.generativeai as genai

# Step 1: Configure Gemini with API key
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

# Step 2: Create the AI model
model = genai.GenerativeModel("gemini-2.5-flash")


def understand_command(user_text, task_list):
    """
    Takes natural language and returns structured JSON.
    
    Examples:
        "Create task buy milk"     → {"action": "create", "title": "buy milk"}
        "Mark buy milk as completed"    → {"action": "update", "title": "buy milk", "status": "completed"}
        "Delete buy milk"          → {"action": "delete", "title": "buy milk"}
    """
    
    # Step 3: Write a clear prompt for the AI
    prompt = f"""
You are a task assistant. Read the user's message and return JSON only.

Current tasks in database:
{task_list}

Actions you can do:
1. create - Add a new task
2. update - Change task status
3. delete - Remove a task

Rules:
- Return ONLY valid JSON, no other text
- For update/delete, match the task title from the list above
- Return the status EXACTLY as the user says it (do not change or correct it)

Examples:
User: "Create task buy milk"
Output: {{"action": "create", "title": "buy milk"}}

User: "Mark buy milk as done"
Output: {{"action": "update", "title": "buy milk", "status": "done"}}

User: "Set task to finished"
Output: {{"action": "update", "title": "task", "status": "finished"}}

User: "Mark milk as inprogress"
Output: {{"action": "update", "title": "milk", "status": "inprogress"}}

User: "Delete buy milk task"
Output: {{"action": "delete", "title": "buy milk"}}

User: "Hello how are you"
Output: {{"action": "unknown"}}

Now process this:
User: "{user_text}"
Output:
"""
    
    # Step 4: Send to Gemini and get response
    print("=" * 50)
    print("RAW REQUEST (Prompt sent to AI):")
    print("=" * 50)
    print(prompt)
    print("=" * 50)
    
    response = model.generate_content(prompt)
    
    # Step 5: Get the text from response
    response_text = response.text.strip()
    
    print("RAW RESPONSE (AI returned):")
    print("=" * 50)
    print(response_text)
    print("=" * 50)
    
    # Step 6: Clean up the response (remove markdown if present)
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])
    
    # Step 7: Convert text to Python dictionary
    try:
        result = json.loads(response_text)
        print("PARSED RESULT:")
        print(result)
        print("=" * 50)
        return result
    except:
        return {"action": "unknown", "error": "Could not parse AI response"}
