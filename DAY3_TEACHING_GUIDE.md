# Day 3 – AI Task Manager (2 Hours)

## Objective
Build a single-page AI task manager where you can talk naturally to create, update, and delete tasks.

---

## What We're Building Today

(Write on board)

```
One Page - Three Actions:

"Create task buy milk"     → Adds new task
"I bought the milk"        → Marks task as done  
"Delete buy milk"          → Removes task
```

---

## The Flow

```
User Types Natural Language
        ↓
    AI (Gemini)
        ↓
    JSON Output
        ↓
    Database Action
        ↓
    Show Updated List
```

---

## Part 1: Setup (10 minutes)

### 1.1 Install Packages

```
pip install google-generativeai python-dotenv
```

### 1.2 Get API Key

1. Go to: https://aistudio.google.com/apikey
2. Create API Key
3. Copy it

### 1.3 Create `.env` file

```
GEMINI_API_KEY=your-key-here
```

### 1.4 Add to settings.py (at top)

```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Part 2: AI Helper (20 minutes)

### File: tasks/ai_helper.py

```python
import os
import json
import google.generativeai as genai

# Connect to Gemini
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")


def understand_command(user_text, task_list):
    """
    Converts natural language to JSON.
    """
    
    prompt = f"""
You are a task assistant. Return JSON only.

Current tasks:
{task_list}

Actions:
1. create - Add new task
2. update - Change status to "done" or "pending"
3. delete - Remove task

Examples:
"Create task buy milk" → {{"action": "create", "title": "buy milk"}}
"I bought the milk"    → {{"action": "update", "title": "buy milk", "status": "done"}}
"Delete buy milk"      → {{"action": "delete", "title": "buy milk"}}

User: "{user_text}"
Output:
"""
    
    response = model.generate_content(prompt)
    response_text = response.text.strip()
    
    # Clean markdown if present
    if response_text.startswith("```"):
        lines = response_text.split("\n")
        response_text = "\n".join(lines[1:-1])
    
    try:
        return json.loads(response_text)
    except:
        return {"action": "unknown"}
```

(Write on board)
```
Prompt tells AI:
1. What tasks exist
2. What actions are allowed
3. Examples of input → output
```

---

## Part 3: Views (20 minutes)

### File: tasks/views.py

```python
from django.shortcuts import get_object_or_404, render
from .models import Task


def home(request):
    """
    Single page that handles everything.
    """
    
    tasks = Task.objects.all()
    message = None
    error = None
    
    if request.method == "POST":
        form_type = request.POST.get("form_type")
        
        # ----- AI COMMAND -----
        if form_type == "ai":
            command = request.POST.get("command")
            
            # Get task list for AI
            task_list = [f"- {t.title} ({t.status})" for t in tasks]
            task_list_text = "\n".join(task_list)
            
            # Send to AI
            from .ai_helper import understand_command
            ai_result = understand_command(command, task_list_text)
            
            # Process result
            result = process_ai_command(ai_result)
            message = result.get("message")
            error = result.get("error")
            tasks = Task.objects.all()
        
        # ----- MANUAL MARK DONE -----
        elif form_type == "mark_done":
            task_id = request.POST.get("task_id")
            task = get_object_or_404(Task, id=task_id)
            task.status = "done"
            task.save()
            message = f"Marked '{task.title}' as done"
            tasks = Task.objects.all()
        
        # ----- MANUAL DELETE -----
        elif form_type == "delete":
            task_id = request.POST.get("task_id")
            task = get_object_or_404(Task, id=task_id)
            title = task.title
            task.delete()
            message = f"Deleted '{title}'"
            tasks = Task.objects.all()
    
    return render(request, "tasks/home.html", {
        "tasks": tasks,
        "message": message,
        "error": error,
    })


def process_ai_command(ai_result):
    """
    Execute AI command on database.
    """
    
    action = ai_result.get("action")
    
    # CREATE
    if action == "create":
        title = ai_result.get("title")
        Task.objects.create(title=title)
        return {"message": f"Created: {title}"}
    
    # UPDATE
    elif action == "update":
        title = ai_result.get("title")
        status = ai_result.get("status")
        
        # Whitelist check
        if status not in ["done", "pending"]:
            return {"error": f"Invalid status: {status}"}
        
        # Find task
        task = Task.objects.filter(title__icontains=title).first()
        if not task:
            return {"error": f"Task not found: {title}"}
        
        task.status = status
        task.save()
        return {"message": f"Updated '{task.title}' to {status}"}
    
    # DELETE
    elif action == "delete":
        title = ai_result.get("title")
        task = Task.objects.filter(title__icontains=title).first()
        if not task:
            return {"error": f"Task not found: {title}"}
        
        task.delete()
        return {"message": f"Deleted: {title}"}
    
    else:
        return {"error": "I didn't understand that"}
```

(Write on board)
```
One View - Three Actions:
- form_type = "ai"        → Process with AI
- form_type = "mark_done" → Manual button
- form_type = "delete"    → Manual button
```

---

## Part 4: Template (15 minutes)

### File: tasks/templates/tasks/home.html

```html
<!DOCTYPE html>
<html>
<head>
    <title>AI Task Manager</title>
</head>
<body>
    <h1>AI Task Manager</h1>
    
    <!-- TALK TO AI -->
    <div style="background: #f0f0f0; padding: 15px;">
        <h3>Talk to AI</h3>
        <form method="POST">
            {% csrf_token %}
            <input type="hidden" name="form_type" value="ai">
            <input type="text" name="command" size="50">
            <button type="submit">Send</button>
        </form>
        <small>Try: "Create task buy milk"</small>
    </div>
    
    <!-- MESSAGE -->
    {% if message %}
    <p style="color: green;">✓ {{ message }}</p>
    {% endif %}
    
    {% if error %}
    <p style="color: red;">✗ {{ error }}</p>
    {% endif %}
    
    <!-- TASK LIST -->
    <div style="border: 1px solid #ccc; padding: 15px;">
        <h3>My Tasks</h3>
        
        {% for task in tasks %}
        <p>
            {{ task.title }} - {{ task.status }}
            
            <!-- Mark Done Button -->
            <form method="POST" style="display: inline;">
                {% csrf_token %}
                <input type="hidden" name="form_type" value="mark_done">
                <input type="hidden" name="task_id" value="{{ task.id }}">
                <button>✓ Done</button>
            </form>
            
            <!-- Delete Button -->
            <form method="POST" style="display: inline;">
                {% csrf_token %}
                <input type="hidden" name="form_type" value="delete">
                <input type="hidden" name="task_id" value="{{ task.id }}">
                <button>🗑 Delete</button>
            </form>
        </p>
        {% empty %}
        <p>No tasks yet</p>
        {% endfor %}
    </div>
</body>
</html>
```

(Write on board)
```
form_type tells view which action to do:
- "ai"        → Send to Gemini
- "mark_done" → Update status
- "delete"    → Remove task
```

---

## Part 5: URL (5 minutes)

### File: tasks/urls.py

```python
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home),
]
```

Say:
"Just one URL, one page, everything happens here."

---

## Part 6: Test (20 minutes)

Run server:
```
python manage.py runserver
```

Go to: http://localhost:8000/

### Try These Commands:

| Say This | What Happens |
|----------|--------------|
| "Create task buy milk" | Adds "buy milk" |
| "Create task read book" | Adds "read book" |
| "I finished the book" | Marks "read book" as done |
| "Mark buy milk as done" | Marks "buy milk" as done |
| "Delete buy milk" | Removes "buy milk" |
| "Hello" | Error: didn't understand |

---

## Summary

(Write on board)

```
ONE PAGE:
┌─────────────────────────────┐
│  [Talk to AI input box]     │
├─────────────────────────────┤
│  Task 1  [Done] [Delete]    │
│  Task 2  [Done] [Delete]    │
│  Task 3  [Done] [Delete]    │
└─────────────────────────────┘

THREE ACTIONS:
- Create → Add to database
- Update → Change status
- Delete → Remove from database
```

---

## Key Points

| Concept | Explanation |
|---------|-------------|
| One Template | Everything on one page |
| form_type | Hidden field tells view what to do |
| AI Prompt | Includes current tasks so AI knows what exists |
| Whitelist | Status can only be "done" or "pending" |
| Fallback Buttons | Manual buttons if AI fails |

---

## Files Summary

```
.env                    → API Key
tasks/ai_helper.py      → AI Logic  
tasks/views.py          → One view (home)
tasks/urls.py           → One URL
tasks/templates/tasks/home.html → One page
```

---

## Why This Design?

(Write on board)

```
Simple:
- One page to understand
- One view to explain
- AI + Manual buttons = backup option

Safe:
- Whitelist for status values
- Task must exist to update/delete
- Same rules every time = deterministic
```
